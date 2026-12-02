"""Fail-closed remediation execution using verified device adapters."""

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import StrEnum
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from scripts.config_audit.backup import (
    BackupRepository,
    DEFAULT_RUNTIME_FILES,
)
from scripts.config_audit.canonical_hash import canonical_sha256
from scripts.config_audit.normalizer import normalize_frr_config
from scripts.config_audit.models import NormalizedConfig
from scripts.config_audit.remediation import (
    RemediationPlan,
    RemediationPlanStatus,
    build_remediation_plan,
)
from scripts.config_audit.remediation_policy import RemediationPolicy
from scripts.config_audit.remediation_approval import (
    RemediationApproval,
    calculate_plan_sha256,
    verify_approval,
)
from scripts.config_audit.remediation_adapter import (
    DeviceSnapshot,
)


class ExecutionError(ValueError):
    """Raised when remediation execution cannot proceed safely."""


class ExecutionState(StrEnum):
    PENDING = "pending"
    VALIDATING = "validating"
    SNAPSHOTTING = "snapshotting"
    BACKING_UP = "backing_up"
    EXECUTING = "executing"
    VERIFYING = "verifying"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLBACK_REQUIRED = "rollback_required"
    ROLLED_BACK = "rolled_back"
    ROLLBACK_FAILED = "rollback_failed"


class ExecutionStatus(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    ROLLBACK_FAILED = "rollback_failed"


@dataclass(frozen=True, slots=True)
class ExecutionResult:
    device: str
    run_id: str
    status: ExecutionStatus
    state_history: tuple[ExecutionState, ...]
    backup_id: str | None
    backup_path: str | None
    applied_actions: int
    final_sha256: str | None
    error: str | None
    recovery_error: str | None
    execution_id: str | None = None
    report_path: str | None = None
    report_error: str | None = None


class RemediationExecutor:
    """Orchestrate approved remediation with verified backup and recovery."""

    def __init__(
        self,
        adapter,
        backup_repository,
        *,
        report_directory=None,
    ):
        required_adapter_methods = (
            "get_device_identity",
            "capture_snapshot",
            "get_running_config",
            "apply_action",
            "restore_snapshot",
        )

        for method in required_adapter_methods:
            if not callable(getattr(adapter, method, None)):
                raise TypeError(
                    f"Adapter is missing required method: {method}"
                )

        if not callable(
            getattr(backup_repository, "create_backup", None)
        ) or not callable(
            getattr(backup_repository, "verify_backup", None)
        ):
            raise TypeError("Invalid backup repository.")

        self.adapter = adapter
        self.backup_repository = backup_repository
        self.report_directory = (
            Path(report_directory).expanduser()
            if report_directory is not None
            else None
        )

    def _persist_execution_report(
        self,
        result,
        approval,
        started_at,
        report_start_error=None,
    ):
        """Persist report without changing execution outcome."""

        if self.report_directory is None:
            return result

        if report_start_error is not None:
            return replace(
                result,
                report_error=report_start_error,
            )

        execution_id = None

        try:
            execution_id = uuid4().hex
            finished_at = datetime.now(timezone.utc).isoformat()

            from scripts.config_audit.remediation_execution_report import (
                build_execution_report,
                write_execution_report,
            )

            report = build_execution_report(
                result,
                approval,
                execution_id=execution_id,
                started_at=started_at,
                finished_at=finished_at,
                allow_invalid_approval=True,
            )

            output_path = (
                self.report_directory / f"{execution_id}.json"
            )

            saved_path = write_execution_report(
                report,
                output_path,
            )

            return replace(
                result,
                execution_id=execution_id,
                report_path=str(saved_path),
            )

        except Exception as exc:
            return replace(
                result,
                execution_id=execution_id,
                report_error=(
                    f"{type(exc).__name__}: "
                    "report generation or persistence failed"
                ),
            )

    @staticmethod
    def _validate_plan(plan, desired, policy):
        if not isinstance(plan, RemediationPlan):
            raise TypeError("plan must be a RemediationPlan.")

        if not isinstance(desired, NormalizedConfig):
            raise TypeError("desired must be a NormalizedConfig.")

        if not isinstance(policy, RemediationPolicy):
            raise TypeError("policy must be a RemediationPolicy.")

        if plan.status != RemediationPlanStatus.READY:
            raise ExecutionError("Only READY plans can be executed.")

        if not plan.requires_approval:
            raise ExecutionError("Explicit approval is required.")

        if plan.total_actions == 0 or plan.blocked_actions:
            raise ExecutionError("Plan contains no actions or blocked actions.")

    def _rebuild_plan(self, original_plan, desired, policy, snapshot):
        if not isinstance(snapshot, DeviceSnapshot):
            raise ExecutionError("Adapter returned an invalid snapshot.")

        actual = normalize_frr_config(
            snapshot.running_config,
            evidence=True,
        )

        actual_hash = canonical_sha256(actual)

        if actual_hash != original_plan.actual_sha256:
            raise ExecutionError(
                "Actual configuration changed before execution."
            )

        rebuilt = build_remediation_plan(
            desired,
            actual,
            policy,
        )

        if rebuilt.status != RemediationPlanStatus.READY:
            raise ExecutionError(
                "Rebuilt remediation plan is not READY."
            )

        if (
            calculate_plan_sha256(rebuilt)
            != calculate_plan_sha256(original_plan)
        ):
            raise ExecutionError(
                "Rebuilt remediation plan does not match approved plan."
            )

        if any(
            not policy.evaluate(
                action.operation,
                action.path,
                action.command,
            ).allowed
            for action in rebuilt.actions
        ):
            raise ExecutionError(
                "Policy revalidation rejected an action."
            )

        return actual, rebuilt

    def _create_verified_backup(self, snapshot, device):
        with TemporaryDirectory(
            prefix="nca-executor-backup-"
        ) as temporary:
            staging = Path(temporary)
            config_dir = staging / "config"
            runtime_dir = staging / "runtime"

            config_dir.mkdir(mode=0o700)
            runtime_dir.mkdir(mode=0o700)

            for name, content in snapshot.config_files:
                (config_dir / name).write_bytes(content)

            runtime_content = {
                "running-config.txt": snapshot.running_config,
                "version.txt": snapshot.version,
            }

            for name, content in runtime_content.items():
                (runtime_dir / name).write_text(
                    content,
                    encoding="utf-8",
                )

            record = self.backup_repository.create_backup(
                source_dir=config_dir,
                device=device,
                runtime_dir=runtime_dir,
            )

        verification = self.backup_repository.verify_backup(
            record.backup_path
        )

        if verification.device != device:
            raise ExecutionError(
                "Backup device identity mismatch."
            )

        if verification.backup_id != record.backup_id:
            raise ExecutionError(
                "Backup ID verification mismatch."
            )

        expected_files = (
            len(snapshot.config_files)
            + len(DEFAULT_RUNTIME_FILES)
        )

        if verification.verified_files != expected_files:
            raise ExecutionError(
                "Backup file verification count mismatch."
            )

        return record

    @staticmethod
    def _result(
        *,
        device,
        run_id,
        status,
        states,
        backup_record,
        applied_actions,
        final_sha256,
        error,
        recovery_error,
    ):
        return ExecutionResult(
            device=device,
            run_id=run_id,
            status=status,
            state_history=tuple(states),
            backup_id=(
                backup_record.backup_id
                if backup_record is not None
                else None
            ),
            backup_path=(
                backup_record.backup_path
                if backup_record is not None
                else None
            ),
            applied_actions=applied_actions,
            final_sha256=final_sha256,
            error=error,
            recovery_error=recovery_error,
        )

    def execute(
        self,
        plan,
        desired,
        policy,
        approval,
        *,
        device,
        run_id,
    ):
        """Execute a verified remediation plan.

        Pre-execution failures stop without applying actions.
        Failures after an action attempt trigger snapshot recovery.
        """

        started_at = None
        report_start_error = None

        if self.report_directory is not None:
            try:
                started_at = datetime.now(timezone.utc).isoformat()
            except Exception as exc:
                report_start_error = (
                    f"{type(exc).__name__}: "
                    "report start timestamp unavailable"
                )

        states = [ExecutionState.PENDING]
        backup_record = None
        snapshot = None
        applied_actions = 0
        execution_started = False
        final_sha256 = None

        try:
            states.append(ExecutionState.VALIDATING)

            self._validate_plan(plan, desired, policy)

            if not isinstance(approval, RemediationApproval):
                raise ExecutionError("Invalid approval object.")

            if self.adapter.get_device_identity() != device:
                raise ExecutionError("Adapter device identity mismatch.")

            states.append(ExecutionState.SNAPSHOTTING)

            snapshot = self.adapter.capture_snapshot()

            if snapshot.device != device:
                raise ExecutionError("Snapshot device identity mismatch.")

            actual, rebuilt_plan = self._rebuild_plan(
                plan,
                desired,
                policy,
                snapshot,
            )

            verify_approval(
                approval,
                rebuilt_plan,
                device=device,
                run_id=run_id,
            )

            states.append(ExecutionState.BACKING_UP)

            backup_record = self._create_verified_backup(
                snapshot,
                device,
            )

            # Detect configuration changes during backup creation.
            second_snapshot = self.adapter.capture_snapshot()

            if second_snapshot != snapshot:
                raise ExecutionError(
                    "Device configuration changed during backup."
                )

            # Revalidate approval immediately before execution.
            verify_approval(
                approval,
                rebuilt_plan,
                device=device,
                run_id=run_id,
            )

            if self.adapter.get_device_identity() != device:
                raise ExecutionError(
                    "Device identity changed before execution."
                )

            states.append(ExecutionState.EXECUTING)

            for action in rebuilt_plan.actions:
                # Mark before calling the adapter because an adapter
                # could partially apply an action before raising.
                execution_started = True

                self.adapter.apply_action(action)
                applied_actions += 1

            states.append(ExecutionState.VERIFYING)

            final_snapshot = self.adapter.capture_snapshot()

            if final_snapshot.device != device:
                raise ExecutionError(
                    "Post-execution device identity mismatch."
                )

            final_config = normalize_frr_config(
                final_snapshot.running_config,
                evidence=True,
            )

            final_plan = build_remediation_plan(
                desired,
                final_config,
                policy,
            )

            final_sha256 = canonical_sha256(final_config)

            if (
                final_plan.status != RemediationPlanStatus.COMPLIANT
                or final_plan.total_actions != 0
                or final_sha256 != canonical_sha256(desired)
            ):
                raise ExecutionError(
                    "Post-execution compliance verification failed."
                )

            states.append(ExecutionState.SUCCESS)

            result = self._result(
                device=device,
                run_id=run_id,
                status=ExecutionStatus.SUCCESS,
                states=states,
                backup_record=backup_record,
                applied_actions=applied_actions,
                final_sha256=final_sha256,
                error=None,
                recovery_error=None,
            )

            return self._persist_execution_report(
                result,
                approval,
                started_at,
                report_start_error=report_start_error,
            )

        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            recovery_error = None

            if execution_started and snapshot is not None:
                states.append(ExecutionState.ROLLBACK_REQUIRED)

                try:
                    self.adapter.restore_snapshot(snapshot)

                    recovered = self.adapter.capture_snapshot()

                    if recovered != snapshot:
                        raise ExecutionError(
                            "Recovered snapshot does not match original snapshot."
                        )

                    recovered_config = normalize_frr_config(
                        recovered.running_config,
                        evidence=True,
                    )

                    final_sha256 = canonical_sha256(
                        recovered_config
                    )

                    states.append(ExecutionState.ROLLED_BACK)
                    status = ExecutionStatus.ROLLED_BACK

                except Exception as recovery_exc:
                    recovery_error = (
                        f"{type(recovery_exc).__name__}: "
                        f"{recovery_exc}"
                    )

                    states.append(ExecutionState.ROLLBACK_FAILED)
                    status = ExecutionStatus.ROLLBACK_FAILED

            else:
                states.append(ExecutionState.FAILED)
                status = ExecutionStatus.FAILED

            result = self._result(
                device=device,
                run_id=run_id,
                status=status,
                states=states,
                backup_record=backup_record,
                applied_actions=applied_actions,
                final_sha256=final_sha256,
                error=error,
                recovery_error=recovery_error,
            )

            return self._persist_execution_report(
                result,
                approval,
                started_at,
                report_start_error=report_start_error,
            )
