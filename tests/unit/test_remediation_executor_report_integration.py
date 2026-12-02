"""Integration tests for automatic execution report persistence."""

import json
import tempfile
import unittest

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts.config_audit.backup import BackupRepository
from scripts.config_audit.normalizer import normalize_frr_config
from scripts.config_audit.remediation import build_remediation_plan
from scripts.config_audit.remediation_policy import RemediationPolicy
from scripts.config_audit.remediation_approval import create_approval
from scripts.config_audit.remediation_adapter import MockFRRAdapter
from scripts.config_audit.remediation_executor import (
    ExecutionStatus,
    RemediationExecutor,
)


INITIAL_CONFIG = (
    "Current configuration:\n"
    "frr version 10.7.1\n"
    "hostname OLD\n"
    "log stdout\n"
    "end\n"
)

DESIRED_CONFIG = (
    "hostname R1\n"
    "log stdout\n"
)


class TestExecutionReportIntegration(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.report_dir = self.root / "reports"
        self.report_dir.mkdir()

        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
        )

        self.desired = normalize_frr_config(DESIRED_CONFIG)

        self.policy = RemediationPolicy(
            allowed_add_commands=frozenset({
                "hostname R1",
            }),
            allowed_remove_commands=frozenset({
                "hostname OLD",
            }),
        )

        actual = normalize_frr_config(
            self.adapter.get_running_config(),
            evidence=True,
        )

        self.plan = build_remediation_plan(
            self.desired,
            actual,
            self.policy,
        )

        self.approval = create_approval(
            self.plan,
            device="R1",
            run_id="EXEC-INTEGRATION-001",
            approved_by="integration-test",
            ttl_minutes=15,
        )

        self.repository = BackupRepository(
            self.root / "backups"
        )

        self.executor = self.make_executor()

    def tearDown(self):
        self.temp.cleanup()

    def make_executor(self, report_directory=None):
        if report_directory is None:
            report_directory = self.report_dir

        return RemediationExecutor(
            self.adapter,
            self.repository,
            report_directory=report_directory,
        )

    def execute(self, approval=None):
        if approval is None:
            approval = self.approval

        return self.executor.execute(
            self.plan,
            self.desired,
            self.policy,
            approval,
            device="R1",
            run_id="EXEC-INTEGRATION-001",
        )

    def load_report(self, result):
        self.assertIsNotNone(result.execution_id)
        self.assertIsNotNone(result.report_path)

        path = Path(result.report_path)

        self.assertTrue(path.is_file())

        report = json.loads(
            path.read_text(encoding="utf-8")
        )

        self.assertEqual(
            report["execution"]["execution_id"],
            result.execution_id,
        )

        return report

    # 1. SUCCESS automatically creates a report.

    def test_success_creates_report(self):
        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.SUCCESS,
        )

        report = self.load_report(result)

        self.assertEqual(
            report["result"]["status"],
            "success",
        )

        self.assertEqual(
            report["approval"]["metadata_status"],
            "structurally_valid",
        )

        self.assertIsNone(result.report_error)

    # 2. Invalid approval still produces a report.

    def test_invalid_approval_creates_report(self):
        invalid = replace(
            self.approval,
            device="R2",
        )

        result = self.execute(approval=invalid)

        self.assertEqual(
            result.status,
            ExecutionStatus.FAILED,
        )

        report = self.load_report(result)

        self.assertEqual(
            report["result"]["status"],
            "failed",
        )

        self.assertEqual(
            report["approval"]["metadata_status"],
            "invalid",
        )

        self.assertEqual(
            result.applied_actions,
            0,
        )

    # 3. Successful rollback creates a report.

    def test_rolled_back_creates_report(self):
        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_on_action_number=2,
        )

        self.executor = self.make_executor()

        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.ROLLED_BACK,
        )

        report = self.load_report(result)

        self.assertEqual(
            report["result"]["status"],
            "rolled_back",
        )

        self.assertTrue(
            report["result"]["recovery_verified"]
        )

    # 4. Failed rollback creates a report.

    def test_rollback_failed_creates_report(self):
        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_on_action_number=2,
            fail_restore=True,
        )

        self.executor = self.make_executor()

        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.ROLLBACK_FAILED,
        )

        report = self.load_report(result)

        self.assertEqual(
            report["result"]["status"],
            "rollback_failed",
        )

        self.assertFalse(
            report["result"]["recovery_verified"]
        )

    # 5. Report persistence failure does not alter execution.

    def test_missing_report_directory_preserves_success(self):
        missing_directory = (
            self.root / "missing-reports"
        )

        self.executor = self.make_executor(
            report_directory=missing_directory,
        )

        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.SUCCESS,
        )

        self.assertIsNone(result.report_path)
        self.assertIsNotNone(result.report_error)

        actual = normalize_frr_config(
            self.adapter.get_running_config(),
            evidence=True,
        )

        self.assertEqual(
            actual,
            self.desired,
        )

    # 6. Existing report must never be overwritten.

    def test_existing_report_is_never_overwritten(self):
        execution_id = "fixed-integration-id"

        existing = (
            self.report_dir / f"{execution_id}.json"
        )

        original_content = '{"original": true}\n'

        existing.write_text(
            original_content,
            encoding="utf-8",
        )

        with patch(
            "scripts.config_audit.remediation_executor.uuid4",
            return_value=SimpleNamespace(hex=execution_id),
        ):
            result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.SUCCESS,
        )

        self.assertIsNone(result.report_path)
        self.assertIsNotNone(result.report_error)

        self.assertEqual(
            existing.read_text(encoding="utf-8"),
            original_content,
        )



    # 7. UUID generation failure must not trigger rollback.

    def test_uuid_failure_preserves_success(self):
        with patch(
            "scripts.config_audit.remediation_executor.uuid4",
            side_effect=OSError("UUID unavailable"),
        ):
            result = self.execute()

        self.assertEqual(result.status, ExecutionStatus.SUCCESS)
        self.assertIsNone(result.report_path)
        self.assertIsNotNone(result.report_error)

        actual = normalize_frr_config(
            self.adapter.get_running_config(),
            evidence=True,
        )
        self.assertEqual(actual, self.desired)

    # 8. Start timestamp failure must not stop remediation.

    def test_start_timestamp_failure_preserves_success(self):
        with patch(
            "scripts.config_audit.remediation_executor.datetime"
        ) as clock:
            clock.now.side_effect = OSError("Clock unavailable")
            result = self.execute()

        self.assertEqual(result.status, ExecutionStatus.SUCCESS)
        self.assertIsNone(result.report_path)
        self.assertIsNotNone(result.report_error)

        actual = normalize_frr_config(
            self.adapter.get_running_config(),
            evidence=True,
        )
        self.assertEqual(actual, self.desired)

    # 9. FAILED status survives report persistence failure.

    def test_failed_status_survives_report_failure(self):
        missing = self.root / "missing-failed-reports"
        self.executor = self.make_executor(
            report_directory=missing,
        )

        invalid = replace(self.approval, device="R2")
        result = self.execute(approval=invalid)

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertIsNotNone(result.report_error)
        self.assertIsNone(result.report_path)
        self.assertEqual(result.applied_actions, 0)

    # 10. ROLLED_BACK status survives report persistence failure.

    def test_rolled_back_status_survives_report_failure(self):
        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_on_action_number=2,
        )
        self.executor = self.make_executor(
            report_directory=self.root / "missing-rollback-reports",
        )

        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.ROLLED_BACK,
        )
        self.assertIsNotNone(result.report_error)
        self.assertIsNone(result.report_path)

    # 11. ROLLBACK_FAILED status survives report persistence failure.

    def test_rollback_failed_status_survives_report_failure(self):
        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_on_action_number=2,
            fail_restore=True,
        )
        self.executor = self.make_executor(
            report_directory=self.root / "missing-rollback-failed-reports",
        )

        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.ROLLBACK_FAILED,
        )
        self.assertIsNotNone(result.report_error)
        self.assertIsNone(result.report_path)
        self.assertIsNotNone(result.recovery_error)

    # 12. Missing approval is explicitly recorded as unavailable.

    def test_unavailable_approval_metadata_is_recorded(self):
        result = self.executor.execute(
            self.plan,
            self.desired,
            self.policy,
            None,
            device="R1",
            run_id="EXEC-INTEGRATION-001",
        )

        self.assertEqual(result.status, ExecutionStatus.FAILED)

        report = self.load_report(result)

        self.assertEqual(
            report["approval"]["metadata_status"],
            "unavailable",
        )

        self.assertIsNone(report["hashes"]["plan_sha256"])
        self.assertIsNone(report["hashes"]["desired_sha256"])
        self.assertIsNone(report["hashes"]["initial_actual_sha256"])

        self.assertEqual(
            report["result"]["status"],
            "failed",
        )


if __name__ == "__main__":
    unittest.main()
