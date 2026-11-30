"""Unit tests for fail-closed remediation execution."""

import tempfile
import unittest

from dataclasses import replace
from pathlib import Path

from scripts.config_audit.backup import (
    BackupError,
    BackupRepository,
)

from scripts.config_audit.canonical_hash import canonical_sha256

from scripts.config_audit.normalizer import normalize_frr_config

from scripts.config_audit.remediation import (
    RemediationPlanStatus,
    build_remediation_plan,
)

from scripts.config_audit.remediation_policy import (
    RemediationPolicy,
)

from scripts.config_audit.remediation_approval import (
    create_approval,
)

from scripts.config_audit.remediation_adapter import (
    MockFRRAdapter,
)

from scripts.config_audit.remediation_executor import (
    ExecutionStatus,
    ExecutionState,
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


class TestRemediationExecutor(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
        )

        self.desired = normalize_frr_config(
            DESIRED_CONFIG
        )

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
            run_id="EXEC-001",
            approved_by="executor-test",
            ttl_minutes=15,
        )

        self.repository = BackupRepository(
            self.root / "backups"
        )

        self.executor = RemediationExecutor(
            self.adapter,
            self.repository,
        )

    def tearDown(self):
        self.temp.cleanup()

    def execute(self, **kwargs):
        return self.executor.execute(
            kwargs.pop("plan", self.plan),
            kwargs.pop("desired", self.desired),
            kwargs.pop("policy", self.policy),
            kwargs.pop("approval", self.approval),
            device=kwargs.pop("device", "R1"),
            run_id=kwargs.pop("run_id", "EXEC-001"),
        )

    # 1. Successful execution

    def test_successful_execution(self):
        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.SUCCESS,
        )

        self.assertEqual(result.applied_actions, 2)

        actual = normalize_frr_config(
            self.adapter.get_running_config(),
            evidence=True,
        )

        self.assertEqual(
            canonical_sha256(actual),
            canonical_sha256(self.desired),
        )

    # 2. Backup is created

    def test_successful_execution_creates_verified_backup(self):
        result = self.execute()

        self.assertIsNotNone(result.backup_path)
        self.assertTrue(Path(result.backup_path).is_dir())

        verification = self.repository.verify_backup(
            result.backup_path
        )

        self.assertEqual(verification.device, "R1")
        self.assertEqual(verification.backup_id, result.backup_id)
        self.assertEqual(verification.verified_files, 5)

    # 3. Successful state history

    def test_successful_execution_records_states(self):
        result = self.execute()

        self.assertEqual(
            result.state_history,
            (
                ExecutionState.PENDING,
                ExecutionState.VALIDATING,
                ExecutionState.SNAPSHOTTING,
                ExecutionState.BACKING_UP,
                ExecutionState.EXECUTING,
                ExecutionState.VERIFYING,
                ExecutionState.SUCCESS,
            ),
        )

    # 4. Invalid approval

    def test_invalid_approval_is_rejected(self):
        invalid = replace(
            self.approval,
            plan_sha256="0" * 64,
        )

        result = self.execute(approval=invalid)

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)
        self.assertIn("plan has changed", result.error)
        self.assertEqual(self.adapter.executed_actions, ())

    # 5. Wrong device

    def test_wrong_device_is_rejected(self):
        result = self.execute(device="R2")

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)
        self.assertIn("device identity mismatch", result.error.lower())

    # 6. Wrong run ID

    def test_wrong_run_id_is_rejected(self):
        result = self.execute(run_id="OTHER-RUN")

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)
        self.assertIn("run ID mismatch", result.error)

    # 7. Changed actual configuration

    def test_changed_actual_configuration_is_rejected(self):
        self.adapter = MockFRRAdapter(
            "R1",
            "Current configuration:\n"
            "hostname CHANGED\n"
            "log stdout\n"
            "end\n",
        )

        self.executor = RemediationExecutor(
            self.adapter,
            self.repository,
        )

        result = self.execute()

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)
        self.assertIn("Actual configuration changed", result.error)

    # 8. BLOCKED plan

    def test_blocked_plan_is_rejected(self):
        blocked_policy = RemediationPolicy(
            allowed_add_commands=frozenset(),
            allowed_remove_commands=frozenset(),
        )

        actual = normalize_frr_config(
            self.adapter.get_running_config(),
            evidence=True,
        )

        blocked_plan = build_remediation_plan(
            self.desired,
            actual,
            blocked_policy,
        )

        self.assertEqual(
            blocked_plan.status,
            RemediationPlanStatus.BLOCKED,
        )

        result = self.execute(
            plan=blocked_plan,
            policy=blocked_policy,
        )

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)

    # 9. Invalid backup verification

    def test_backup_verification_failure_stops_execution(self):
        class FailingRepository:
            def __init__(self, real):
                self.real = real

            def create_backup(self, **kwargs):
                return self.real.create_backup(**kwargs)

            def verify_backup(self, path):
                raise BackupError("Injected backup verification failure.")

        executor = RemediationExecutor(
            self.adapter,
            FailingRepository(self.repository),
        )

        result = executor.execute(
            self.plan,
            self.desired,
            self.policy,
            self.approval,
            device="R1",
            run_id="EXEC-001",
        )

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)
        self.assertIn("backup verification failure", result.error.lower())
        self.assertEqual(self.adapter.executed_actions, ())

    # 10. Backup device mismatch

    def test_backup_device_mismatch_stops_execution(self):
        class WrongDeviceRepository:
            def __init__(self, real):
                self.real = real

            def create_backup(self, **kwargs):
                return self.real.create_backup(**kwargs)

            def verify_backup(self, path):
                return replace(
                    self.real.verify_backup(path),
                    device="R2",
                )

        executor = RemediationExecutor(
            self.adapter,
            WrongDeviceRepository(self.repository),
        )

        result = executor.execute(
            self.plan,
            self.desired,
            self.policy,
            self.approval,
            device="R1",
            run_id="EXEC-001",
        )

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)
        self.assertIn("Backup device identity mismatch", result.error)

    # 11. Snapshot capture failure

    def test_snapshot_failure_stops_execution(self):
        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_capture=True,
        )

        self.executor = RemediationExecutor(
            self.adapter,
            self.repository,
        )

        result = self.execute()

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)
        self.assertEqual(self.adapter.executed_actions, ())

    # 12. Partial execution failure triggers rollback

    def test_execution_failure_triggers_rollback(self):
        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_on_action_number=2,
        )

        self.executor = RemediationExecutor(
            self.adapter,
            self.repository,
        )

        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.ROLLED_BACK,
        )

        self.assertEqual(result.applied_actions, 1)

        self.assertIn(
            ExecutionState.ROLLBACK_REQUIRED,
            result.state_history,
        )

        self.assertIn(
            ExecutionState.ROLLED_BACK,
            result.state_history,
        )

        restored = normalize_frr_config(
            self.adapter.get_running_config(),
            evidence=True,
        )

        original = normalize_frr_config(
            INITIAL_CONFIG,
            evidence=True,
        )

        self.assertEqual(
            canonical_sha256(restored),
            canonical_sha256(original),
        )

    # 13. Rollback failure

    def test_rollback_failure_is_reported(self):
        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_on_action_number=2,
            fail_restore=True,
        )

        self.executor = RemediationExecutor(
            self.adapter,
            self.repository,
        )

        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.ROLLBACK_FAILED,
        )

        self.assertIsNotNone(result.recovery_error)

        self.assertIn(
            ExecutionState.ROLLBACK_FAILED,
            result.state_history,
        )

    # 14. Post-audit failure triggers rollback

    def test_post_audit_failure_triggers_rollback(self):
        class PostAuditDriftAdapter(MockFRRAdapter):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.capture_count = 0

            def capture_snapshot(self):
                self.capture_count += 1

                if self.capture_count == 3:
                    self._commands.append("hostname UNEXPECTED")

                return super().capture_snapshot()

        self.adapter = PostAuditDriftAdapter(
            "R1",
            INITIAL_CONFIG,
        )

        self.executor = RemediationExecutor(
            self.adapter,
            self.repository,
        )

        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.ROLLED_BACK,
        )

        self.assertIn(
            "Post-execution compliance verification failed",
            result.error,
        )

        self.assertNotIn(
            "hostname UNEXPECTED",
            self.adapter.get_running_config(),
        )

    # 15. Configuration changes during backup

    def test_configuration_change_during_backup_stops_execution(self):
        class ChangingAdapter(MockFRRAdapter):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.capture_count = 0

            def capture_snapshot(self):
                self.capture_count += 1

                if self.capture_count == 2:
                    self._commands.append("hostname CHANGED")

                return super().capture_snapshot()

        self.adapter = ChangingAdapter(
            "R1",
            INITIAL_CONFIG,
        )

        self.executor = RemediationExecutor(
            self.adapter,
            self.repository,
        )

        result = self.execute()

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)
        self.assertIn(
            "changed during backup",
            result.error.lower(),
        )

    # 16. Policy changed after approval

    def test_policy_change_invalidates_original_plan(self):
        changed_policy = RemediationPolicy(
            allowed_add_commands=frozenset({
                "hostname R1",
            }),
            allowed_remove_commands=frozenset(),
        )

        result = self.execute(policy=changed_policy)

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)

    # 17. Recovery verifies the full snapshot

    def test_rollback_restores_snapshot_metadata(self):
        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_on_action_number=2,
        )

        self.executor = RemediationExecutor(
            self.adapter,
            self.repository,
        )

        result = self.execute()

        self.assertEqual(
            result.status,
            ExecutionStatus.ROLLED_BACK,
        )

        snapshot = self.adapter.capture_snapshot()

        self.assertEqual(snapshot.device, "R1")
        self.assertEqual(snapshot.version, "FRRouting 10.7.1")
        self.assertEqual(
            dict(snapshot.config_files)["frr.conf"],
            b"hostname OLD\nlog stdout\n",
        )

    # 18. No execution if plan fingerprint is modified

    def test_modified_plan_is_rejected(self):
        modified_plan = replace(
            self.plan,
            actual_sha256="0" * 64,
        )

        result = self.execute(plan=modified_plan)

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)

    # 19. No execution if approval is expired

    def test_expired_approval_is_rejected(self):
        expired = replace(
            self.approval,
            approved_at="2020-01-01T00:00:00+00:00",
            expires_at="2020-01-01T00:15:00+00:00",
        )

        result = self.execute(approval=expired)

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)
        self.assertIn("expired", result.error.lower())

    # 20. Adapter identity mismatch

    def test_adapter_identity_mismatch_stops_execution(self):
        self.adapter = MockFRRAdapter(
            "R2",
            INITIAL_CONFIG,
        )

        self.executor = RemediationExecutor(
            self.adapter,
            self.repository,
        )

        result = self.execute()

        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.applied_actions, 0)


if __name__ == "__main__":
    unittest.main()
