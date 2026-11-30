"""Unit tests for hash-bound remediation approval."""

import json
import tempfile
import unittest

from dataclasses import replace
from datetime import timedelta
from pathlib import Path

from scripts.config_audit.models import (
    ConfigEntry,
    NormalizedConfig,
)

from scripts.config_audit.remediation import (
    RemediationPlanStatus,
    build_remediation_plan,
)

from scripts.config_audit.remediation_policy import (
    RemediationPolicy,
)

from scripts.config_audit.remediation_approval import (
    ApprovalError,
    RemediationApproval,
    create_approval,
    serialize_approval,
    verify_approval,
    write_approval,
)


class TestRemediationApproval(unittest.TestCase):

    APPROVED_AT = "2026-11-30T12:00:00+00:00"

    def setUp(self):
        self.policy = RemediationPolicy(
            allowed_add_commands=frozenset({
                "hostname R1",
            }),
            allowed_remove_commands=frozenset({
                "hostname OLD",
            }),
        )

        self.plan = build_remediation_plan(
            self.config("hostname R1"),
            self.config("hostname OLD"),
            self.policy,
        )

        self.device = "R1"
        self.run_id = "test-run-001"

    @staticmethod
    def config(*commands):
        return NormalizedConfig(
            entries=tuple(
                ConfigEntry(
                    path=(),
                    command=command,
                )
                for command in commands
            )
        )

    def make_approval(
        self,
        plan=None,
        ttl_minutes=15,
        approved_at=None,
    ):
        return create_approval(
            plan or self.plan,
            device=self.device,
            run_id=self.run_id,
            approved_by="operator-test",
            ttl_minutes=ttl_minutes,
            approved_at=approved_at or self.APPROVED_AT,
        )

    def verify(self, approval, plan=None, **kwargs):
        return verify_approval(
            approval,
            plan or self.plan,
            device=kwargs.get("device", self.device),
            run_id=kwargs.get("run_id", self.run_id),
            now=kwargs.get(
                "now",
                "2026-11-30T12:00:30+00:00",
            ),
        )

    # 1. Valid approval

    def test_valid_approval(self):
        approval = self.make_approval()

        result = self.verify(approval)

        self.assertTrue(result)

    # 2. BLOCKED plan rejected

    def test_blocked_plan_rejected(self):
        blocked_policy = RemediationPolicy(
            allowed_add_commands=frozenset(),
            allowed_remove_commands=frozenset(),
        )

        blocked_plan = build_remediation_plan(
            self.config("hostname R1"),
            self.config("hostname OLD"),
            blocked_policy,
        )

        self.assertEqual(
            blocked_plan.status,
            RemediationPlanStatus.BLOCKED,
        )

        with self.assertRaises(ApprovalError):
            self.make_approval(plan=blocked_plan)

    # 3. COMPLIANT plan rejected

    def test_compliant_plan_rejected(self):
        compliant_plan = build_remediation_plan(
            self.config("hostname R1"),
            self.config("hostname R1"),
            self.policy,
        )

        self.assertEqual(
            compliant_plan.status,
            RemediationPlanStatus.COMPLIANT,
        )

        with self.assertRaises(ApprovalError):
            self.make_approval(plan=compliant_plan)

    # 4. Changed plan rejected

    def test_changed_plan_rejected(self):
        approval = self.make_approval()

        changed_action = replace(
            self.plan.actions[0],
            command="hostname CHANGED",
        )

        changed_plan = replace(
            self.plan,
            actions=(
                changed_action,
                *self.plan.actions[1:],
            ),
        )

        with self.assertRaisesRegex(
            ApprovalError,
            "Remediation plan has changed",
        ):
            self.verify(
                approval,
                plan=changed_plan,
            )

    # 5. Changed desired hash rejected

    def test_changed_desired_hash_rejected(self):
        approval = self.make_approval()

        changed_plan = replace(
            self.plan,
            desired_sha256="0" * 64,
        )

        with self.assertRaisesRegex(
            ApprovalError,
            "Desired configuration changed",
        ):
            self.verify(
                approval,
                plan=changed_plan,
            )

    # 6. Changed actual hash rejected

    def test_changed_actual_hash_rejected(self):
        approval = self.make_approval()

        changed_plan = replace(
            self.plan,
            actual_sha256="0" * 64,
        )

        with self.assertRaisesRegex(
            ApprovalError,
            "Actual configuration changed",
        ):
            self.verify(
                approval,
                plan=changed_plan,
            )

    # 7. Wrong device rejected

    def test_wrong_device_rejected(self):
        approval = self.make_approval()

        with self.assertRaisesRegex(
            ApprovalError,
            "device mismatch",
        ):
            self.verify(
                approval,
                device="R2",
            )

    # 8. Wrong Run ID rejected

    def test_wrong_run_id_rejected(self):
        approval = self.make_approval()

        with self.assertRaisesRegex(
            ApprovalError,
            "run ID mismatch",
        ):
            self.verify(
                approval,
                run_id="different-run",
            )

    # 9. Expired approval rejected

    def test_expired_approval_rejected(self):
        approval = self.make_approval(
            ttl_minutes=1,
        )

        with self.assertRaisesRegex(
            ApprovalError,
            "expired",
        ):
            self.verify(
                approval,
                now="2026-11-30T12:01:00+00:00",
            )

    # 10. Future approval timestamp rejected

    def test_future_approval_timestamp_rejected(self):
        approval = self.make_approval()

        with self.assertRaisesRegex(
            ApprovalError,
            "future",
        ):
            self.verify(
                approval,
                now="2026-11-30T11:59:59+00:00",
            )

    # 11. Invalid TTL rejected

    def test_invalid_ttl_rejected(self):
        with self.assertRaises(ApprovalError):
            self.make_approval(ttl_minutes=0)

        with self.assertRaises(ApprovalError):
            self.make_approval(ttl_minutes=61)

        with self.assertRaises(ApprovalError):
            self.make_approval(ttl_minutes=True)

    # 12. Duplicate approval file rejected

    def test_duplicate_approval_file_rejected(self):
        approval = self.make_approval()

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "approval.json"

            write_approval(approval, path)

            with self.assertRaises(FileExistsError):
                write_approval(approval, path)

    # 13. Serialization round-trip

    def test_serialization_round_trip(self):
        approval = self.make_approval()

        serialized = serialize_approval(approval)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "approval.json"

            write_approval(approval, path)

            content = path.read_text(encoding="utf-8")

            self.assertEqual(content, serialized)

            restored = RemediationApproval(
                **json.loads(content)
            )

            self.assertEqual(restored, approval)

    # 14. Invalid timezone rejected

    def test_invalid_timezone_rejected(self):
        invalid_timestamps = (
            "2026-11-30T12:00:00",
            "2026-11-30T12:00:00+07:00",
        )

        for timestamp in invalid_timestamps:
            with self.subTest(timestamp=timestamp):
                with self.assertRaises(ApprovalError):
                    self.make_approval(
                        approved_at=timestamp,
                    )


if __name__ == "__main__":
    unittest.main()
