"""Unit tests for secure remediation execution reports."""

import json
import stat
import tempfile
import unittest

from dataclasses import replace
from pathlib import Path

from scripts.config_audit.models import (
    ConfigEntry,
    NormalizedConfig,
)

from scripts.config_audit.canonical_hash import canonical_sha256

from scripts.config_audit.remediation import build_remediation_plan

from scripts.config_audit.remediation_policy import RemediationPolicy

from scripts.config_audit.remediation_approval import create_approval

from scripts.config_audit.remediation_executor import (
    ExecutionResult,
    ExecutionState,
    ExecutionStatus,
)

from scripts.config_audit.remediation_execution_report import (
    build_execution_report,
    serialize_execution_report,
    write_execution_report,
)


class TestRemediationExecutionReport(unittest.TestCase):

    STARTED = "2026-11-30T08:01:00+00:00"
    FINISHED = "2026-11-30T08:02:00+00:00"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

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
                ConfigEntry(path=(), command="hostname R1"),
            )
        )

        self.actual = NormalizedConfig(
            entries=(
                ConfigEntry(path=(), command="hostname OLD"),
            )
        )

        self.plan = build_remediation_plan(
            self.desired,
            self.actual,
            self.policy,
        )

        self.approval = create_approval(
            self.plan,
            device="R1",
            run_id="EXEC-REPORT-001",
            approved_by="operator-test",
            ttl_minutes=15,
            approved_at="2026-11-30T08:00:00+00:00",
        )

        self.backup_path = str(
            self.root / "backups" / "R1" / "backup-001"
        )

        self.result = ExecutionResult(
            device="R1",
            run_id="EXEC-REPORT-001",
            status=ExecutionStatus.SUCCESS,
            state_history=(
                ExecutionState.PENDING,
                ExecutionState.VALIDATING,
                ExecutionState.SNAPSHOTTING,
                ExecutionState.BACKING_UP,
                ExecutionState.EXECUTING,
                ExecutionState.VERIFYING,
                ExecutionState.SUCCESS,
            ),
            backup_id="backup-001",
            backup_path=self.backup_path,
            applied_actions=2,
            final_sha256=canonical_sha256(self.desired),
            error=None,
            recovery_error=None,
        )

    def tearDown(self):
        self.temp.cleanup()

    def build_report(self, **kwargs):
        defaults = {
            "result": self.result,
            "approval": self.approval,
            "execution_id": "EXEC-ID-001",
            "started_at": self.STARTED,
            "finished_at": self.FINISHED,
        }

        defaults.update(kwargs)

        return build_execution_report(**defaults)

    # 1. Required metadata

    def test_report_contains_required_metadata(self):
        report = self.build_report()

        self.assertEqual(report["schema_version"], "1.0")
        self.assertEqual(
            report["execution"]["execution_id"],
            "EXEC-ID-001",
        )
        self.assertEqual(
            report["execution"]["device"],
            "R1",
        )
        self.assertEqual(
            report["execution"]["run_id"],
            "EXEC-REPORT-001",
        )

    # 2. Approval metadata

    def test_report_contains_approval_metadata(self):
        report = self.build_report()

        self.assertEqual(
            report["approval"]["approved_by"],
            "operator-test",
        )
        self.assertEqual(
            report["approval"]["approved_at"],
            "2026-11-30T08:00:00+00:00",
        )

    # 3. Backup metadata

    def test_report_contains_backup_metadata(self):
        report = self.build_report()

        self.assertEqual(
            report["backup"]["backup_id"],
            "backup-001",
        )
        self.assertEqual(
            report["backup"]["backup_path"],
            self.backup_path,
        )

    # 4. Configuration hashes

    def test_report_contains_configuration_hashes(self):
        report = self.build_report()

        self.assertEqual(
            report["hashes"]["desired_sha256"],
            self.approval.desired_sha256,
        )

        self.assertEqual(
            report["hashes"]["initial_actual_sha256"],
            self.approval.actual_sha256,
        )

        self.assertEqual(
            report["hashes"]["final_sha256"],
            canonical_sha256(self.desired),
        )

    # 5. Successful execution status

    def test_successful_execution_status(self):
        report = self.build_report()

        self.assertEqual(
            report["result"]["status"],
            "success",
        )

        self.assertTrue(
            report["result"]["execution_started"]
        )

        self.assertFalse(
            report["result"]["recovery_performed"]
        )

        self.assertIsNone(
            report["result"]["recovery_verified"]
        )

    # 6. Applied action count

    def test_applied_action_count_is_recorded(self):
        report = self.build_report()

        self.assertEqual(
            report["result"]["applied_actions"],
            2,
        )

    # 7. State history

    def test_state_history_is_recorded(self):
        report = self.build_report()

        self.assertEqual(
            report["state_history"][-1],
            "success",
        )

        self.assertEqual(
            report["state_history"][0],
            "pending",
        )

    # 8. Rolled back execution

    def test_rolled_back_status_is_recorded(self):
        result = replace(
            self.result,
            status=ExecutionStatus.ROLLED_BACK,
            state_history=(
                ExecutionState.PENDING,
                ExecutionState.VALIDATING,
                ExecutionState.SNAPSHOTTING,
                ExecutionState.BACKING_UP,
                ExecutionState.EXECUTING,
                ExecutionState.ROLLBACK_REQUIRED,
                ExecutionState.ROLLED_BACK,
            ),
            applied_actions=1,
            final_sha256=canonical_sha256(self.actual),
            error="Injected execution failure.",
        )

        report = self.build_report(result=result)

        self.assertEqual(
            report["result"]["status"],
            "rolled_back",
        )

        self.assertTrue(
            report["result"]["recovery_performed"]
        )

        self.assertTrue(
            report["result"]["recovery_verified"]
        )

    # 9. Rollback failure

    def test_rollback_failure_is_recorded(self):
        result = replace(
            self.result,
            status=ExecutionStatus.ROLLBACK_FAILED,
            state_history=(
                ExecutionState.PENDING,
                ExecutionState.VALIDATING,
                ExecutionState.SNAPSHOTTING,
                ExecutionState.BACKING_UP,
                ExecutionState.EXECUTING,
                ExecutionState.ROLLBACK_REQUIRED,
                ExecutionState.ROLLBACK_FAILED,
            ),
            applied_actions=1,
            final_sha256=None,
            error="Injected execution failure.",
            recovery_error="Injected restoration failure.",
        )

        report = self.build_report(result=result)

        self.assertEqual(
            report["result"]["status"],
            "rollback_failed",
        )

        self.assertFalse(
            report["result"]["recovery_verified"]
        )

        self.assertIsNotNone(
            report["result"]["recovery_error"]
        )

    # 10. Failed before execution

    def test_pre_execution_failure_is_recorded(self):
        result = replace(
            self.result,
            status=ExecutionStatus.FAILED,
            state_history=(
                ExecutionState.PENDING,
                ExecutionState.VALIDATING,
                ExecutionState.FAILED,
            ),
            backup_id=None,
            backup_path=None,
            applied_actions=0,
            final_sha256=None,
            error="Approval validation failed.",
        )

        report = self.build_report(result=result)

        self.assertEqual(
            report["result"]["status"],
            "failed",
        )

        self.assertFalse(
            report["result"]["execution_started"]
        )

        self.assertIsNone(
            report["backup"]["backup_id"]
        )

    # 11. Invalid execution ID

    def test_path_traversal_execution_id_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "execution_id",
        ):
            self.build_report(execution_id="../unsafe")

    # 12. Approval device mismatch

    def test_wrong_approval_device_is_rejected(self):
        approval = replace(
            self.approval,
            device="R2",
        )

        with self.assertRaisesRegex(
            ValueError,
            "device",
        ):
            self.build_report(approval=approval)

    # 13. Approval Run ID mismatch

    def test_wrong_approval_run_id_is_rejected(self):
        approval = replace(
            self.approval,
            run_id="OTHER-RUN",
        )

        with self.assertRaisesRegex(
            ValueError,
            "Run ID",
        ):
            self.build_report(approval=approval)

    # 14. Invalid approval hash

    def test_invalid_approval_hash_is_rejected(self):
        approval = replace(
            self.approval,
            plan_sha256="invalid",
        )

        with self.assertRaisesRegex(
            ValueError,
            "plan_sha256",
        ):
            self.build_report(approval=approval)

    # 15. Status and state mismatch

    def test_status_state_mismatch_is_rejected(self):
        result = replace(
            self.result,
            state_history=(
                ExecutionState.PENDING,
                ExecutionState.FAILED,
            ),
        )

        with self.assertRaisesRegex(
            ValueError,
            "status and final state mismatch",
        ):
            self.build_report(result=result)

    # 16. Invalid action count

    def test_negative_action_count_is_rejected(self):
        result = replace(
            self.result,
            applied_actions=-1,
        )

        with self.assertRaisesRegex(
            ValueError,
            "action count",
        ):
            self.build_report(result=result)

    # 17. Boolean action count

    def test_boolean_action_count_is_rejected(self):
        result = replace(
            self.result,
            applied_actions=True,
        )

        with self.assertRaisesRegex(
            ValueError,
            "action count",
        ):
            self.build_report(result=result)

    # 18. Naive timestamp

    def test_naive_started_timestamp_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "timezone",
        ):
            self.build_report(
                started_at="2026-11-30T08:01:00"
            )

    # 19. Invalid timeline

    def test_finish_before_start_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "precede",
        ):
            self.build_report(
                started_at="2026-11-30T08:02:00+00:00",
                finished_at="2026-11-30T08:01:00+00:00",
            )

    # 20. Sensitive error redaction

    def test_sensitive_error_is_redacted(self):
        result = replace(
            self.result,
            status=ExecutionStatus.FAILED,
            state_history=(
                ExecutionState.PENDING,
                ExecutionState.VALIDATING,
                ExecutionState.FAILED,
            ),
            backup_id=None,
            backup_path=None,
            applied_actions=0,
            final_sha256=None,
            error="Failure while setting password NCA_SECRET_123",
        )

        report = self.build_report(result=result)
        serialized = serialize_execution_report(report)

        self.assertNotIn("NCA_SECRET_123", serialized)
        self.assertIn("[REDACTED", serialized)

    # 21. Extended sensitive error formats

    def test_extended_sensitive_error_formats_are_redacted(self):
        cases = (
            (
                "Failure: password=NCA_PASSWORD_123",
                "NCA_PASSWORD_123",
            ),
            (
                "Failure: token: NCA_TOKEN_123",
                "NCA_TOKEN_123",
            ),
            (
                "Failure: api-key=NCA_API_KEY_123",
                "NCA_API_KEY_123",
            ),
            (
                "Failure: Authorization: Bearer NCA_BEARER_123",
                "NCA_BEARER_123",
            ),
            (
                "Authentication failed\n"
                "  tacacs-server host 10.0.0.1 key NCA_TACACS_123",
                "NCA_TACACS_123",
            ),
        )

        for message, secret in cases:
            with self.subTest(message=message):
                result = replace(
                    self.result,
                    status=ExecutionStatus.FAILED,
                    state_history=(
                        ExecutionState.PENDING,
                        ExecutionState.VALIDATING,
                        ExecutionState.FAILED,
                    ),
                    backup_id=None,
                    backup_path=None,
                    applied_actions=0,
                    final_sha256=None,
                    error=message,
                )

                report = self.build_report(result=result)
                serialized = serialize_execution_report(report)

                self.assertNotIn(secret, serialized)
                self.assertIn("[REDACTED", serialized)

    # 22. Sensitive recovery error redaction

    def test_sensitive_recovery_error_is_redacted(self):
        result = replace(
            self.result,
            status=ExecutionStatus.ROLLBACK_FAILED,
            state_history=(
                ExecutionState.PENDING,
                ExecutionState.VALIDATING,
                ExecutionState.SNAPSHOTTING,
                ExecutionState.BACKING_UP,
                ExecutionState.EXECUTING,
                ExecutionState.ROLLBACK_REQUIRED,
                ExecutionState.ROLLBACK_FAILED,
            ),
            applied_actions=1,
            final_sha256=None,
            error="Execution failed.",
            recovery_error=(
                "Authorization: Bearer NCA_RECOVERY_BEARER_123"
            ),
        )

        report = self.build_report(result=result)
        serialized = serialize_execution_report(report)

        self.assertNotIn("NCA_RECOVERY_BEARER_123", serialized)
        self.assertIn("[REDACTED", serialized)

    # 23. Serializer rejects extended sensitive content

    def test_serializer_rejects_extended_sensitive_content(self):
        report = self.build_report()

        report["unexpected"] = (
            "Authorization: Bearer NCA_SERIALIZER_BEARER_123"
        )

        with self.assertRaisesRegex(
            ValueError,
            "sensitive content",
        ):
            serialize_execution_report(report)

    # 24. Deterministic serialization

    def test_serialization_is_deterministic(self):
        report = self.build_report()

        first = serialize_execution_report(report)
        second = serialize_execution_report(report)

        self.assertEqual(first, second)

        parsed = json.loads(first)

        self.assertEqual(
            parsed["result"]["status"],
            "success",
        )

    # 25. Sensitive content rejected by serializer

    def test_serializer_rejects_sensitive_content(self):
        report = self.build_report()
        report["unexpected"] = "password NCA_SECRET_456"

        with self.assertRaisesRegex(
            ValueError,
            "sensitive content",
        ):
            serialize_execution_report(report)

    # 26. Existing report is never overwritten

    def test_existing_report_is_never_overwritten(self):
        report = self.build_report()
        output = self.root / "execution.json"

        write_execution_report(report, output)

        original = output.read_text(encoding="utf-8")

        with self.assertRaises(FileExistsError):
            write_execution_report(report, output)

        self.assertEqual(
            output.read_text(encoding="utf-8"),
            original,
        )

    # 24. Missing parent rejected

    def test_missing_report_parent_is_rejected(self):
        output = self.root / "missing" / "execution.json"

        with self.assertRaisesRegex(
            ValueError,
            "parent",
        ):
            write_execution_report(
                self.build_report(),
                output,
            )

    # 25. Private file permissions

    def test_report_file_permissions_are_restricted(self):
        output = self.root / "private-execution.json"

        write_execution_report(
            self.build_report(),
            output,
        )

        mode = stat.S_IMODE(output.stat().st_mode)

        self.assertEqual(mode, 0o600)


if __name__ == "__main__":
    unittest.main()
