"""Unit tests for secure remediation JSON reports."""

import json
import tempfile
import unittest

from dataclasses import replace
from pathlib import Path

from scripts.config_audit.models import (
    ConfigEntry,
    NormalizedConfig,
)

from scripts.config_audit.remediation import (
    PlannedAction,
    build_remediation_plan,
)

from scripts.config_audit.remediation_policy import (
    PolicyDecision,
    PolicyStatus,
    RemediationOperation,
    RemediationPolicy,
)

from scripts.config_audit.remediation_report import (
    build_remediation_report,
    serialize_remediation_report,
    write_remediation_report,
)


class TestRemediationReport(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.policy = RemediationPolicy(
            allowed_add_commands=frozenset({
                "hostname R1",
            }),
            allowed_remove_commands=frozenset({
                "hostname OLD",
            }),
        )

        self.desired = NormalizedConfig(
            entries=(
                ConfigEntry(
                    path=(),
                    command="hostname R1",
                ),
            )
        )

        self.actual = NormalizedConfig(
            entries=(
                ConfigEntry(
                    path=(),
                    command="hostname OLD",
                ),
            )
        )

        self.plan = build_remediation_plan(
            self.desired,
            self.actual,
            self.policy,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def build_report(self, **kwargs):
        defaults = {
            "plan": self.plan,
            "run_id": "REM-TEST-001",
            "device": "R1",
            "desired_source": "configs/desired/R1/frr.conf",
            "actual_source": "running-config.txt",
            "generated_at": "2026-11-30T08:00:00+00:00",
        }

        defaults.update(kwargs)

        return build_remediation_report(**defaults)

    def test_report_contains_required_metadata(self):
        report = self.build_report()

        self.assertEqual(report["schema_version"], "1.0")
        self.assertEqual(
            report["remediation"]["run_id"],
            "REM-TEST-001",
        )
        self.assertEqual(
            report["remediation"]["device"],
            "R1",
        )
        self.assertEqual(
            report["result"]["status"],
            "ready",
        )

    def test_execution_is_always_disabled(self):
        report = self.build_report()

        self.assertIs(
            report["result"]["execution_enabled"],
            False,
        )

    def test_report_contains_valid_configuration_hashes(self):
        report = self.build_report()

        self.assertEqual(
            len(report["hashes"]["desired_sha256"]),
            64,
        )
        self.assertEqual(
            len(report["hashes"]["actual_sha256"]),
            64,
        )

    def test_allowed_commands_are_recorded(self):
        report = self.build_report()

        self.assertEqual(len(report["actions"]), 2)

        for action in report["actions"]:
            self.assertFalse(action["command_redacted"])
            self.assertEqual(
                action["policy"]["status"],
                "allowed",
            )
            self.assertIsNotNone(action["command"])

    def test_blocked_credentials_are_redacted(self):
        secret = "NCA_REPORT_SECRET_12345"

        actual = NormalizedConfig(
            entries=(
                ConfigEntry(path=(), command="hostname R1"),
                ConfigEntry(
                    path=(),
                    command=f"username admin password {secret}",
                ),
            )
        )

        blocked_plan = build_remediation_plan(
            self.desired,
            actual,
            RemediationPolicy(
                allowed_add_commands=frozenset(),
                allowed_remove_commands=frozenset(),
            ),
        )

        report = self.build_report(plan=blocked_plan)
        serialized = serialize_remediation_report(report)

        self.assertNotIn(secret, serialized)
        self.assertIsNone(report["actions"][0]["command"])
        self.assertTrue(report["actions"][0]["command_redacted"])
        self.assertEqual(
            report["actions"][0]["policy"]["status"],
            "blocked",
        )

    def test_sensitive_command_cannot_be_marked_allowed(self):
        secret = "NCA_REPORT_SECRET_67890"

        actual = NormalizedConfig(
            entries=(
                ConfigEntry(
                    path=(),
                    command=f"username admin password {secret}",
                ),
            )
        )

        blocked_plan = build_remediation_plan(
            self.desired,
            actual,
            RemediationPolicy(
                allowed_add_commands=frozenset(),
                allowed_remove_commands=frozenset(),
            ),
        )

        unsafe_action = replace(
            blocked_plan.actions[0],
            policy_decision=PolicyDecision(
                PolicyStatus.ALLOWED,
                "test",
            ),
        )

        unsafe_plan = replace(
            blocked_plan,
            actions=(unsafe_action,),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Sensitive command",
        ):
            self.build_report(plan=unsafe_plan)

    def test_invalid_hash_is_rejected(self):
        invalid_plan = replace(
            self.plan,
            desired_sha256="invalid-hash",
        )

        with self.assertRaisesRegex(
            ValueError,
            "desired_sha256",
        ):
            self.build_report(plan=invalid_plan)

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "timezone",
        ):
            self.build_report(
                generated_at="2026-11-30T08:00:00"
            )

    def test_path_traversal_run_id_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "run_id",
        ):
            self.build_report(run_id="../unsafe")

    def test_serialization_is_deterministic(self):
        report = self.build_report()

        first = serialize_remediation_report(report)
        second = serialize_remediation_report(report)

        self.assertEqual(first, second)

        parsed = json.loads(first)

        self.assertEqual(
            parsed["result"]["execution_enabled"],
            False,
        )

    def test_existing_report_is_never_overwritten(self):
        report = self.build_report()

        output = self.root / "REM-TEST-001.json"

        write_remediation_report(report, output)

        original = output.read_text(encoding="utf-8")

        with self.assertRaises(FileExistsError):
            write_remediation_report(report, output)

        self.assertEqual(
            output.read_text(encoding="utf-8"),
            original,
        )

    def test_missing_report_parent_is_rejected(self):
        report = self.build_report()

        output = self.root / "missing" / "report.json"

        with self.assertRaises(ValueError):
            write_remediation_report(report, output)


if __name__ == "__main__":
    unittest.main()
