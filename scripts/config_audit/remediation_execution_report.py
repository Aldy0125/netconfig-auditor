"""Secure, immutable JSON reports for remediation execution."""

import json
import os
import re

from datetime import datetime
from pathlib import Path

from scripts.config_audit.remediation_approval import (
    RemediationApproval,
)
from scripts.config_audit.remediation_policy import (
    RemediationPolicy,
)
from scripts.config_audit.remediation_executor import (
    ExecutionResult,
    ExecutionState,
    ExecutionStatus,
)


SCHEMA_VERSION = "1.0"

_HASH_PATTERN = re.compile(r"[0-9a-fA-F]{64}")


_SENSITIVE_ERROR_PATTERN = re.compile(
    "(?:"
    + RemediationPolicy.SENSITIVE_COMMAND_PATTERN.pattern
    + r")|"
    + r"\b(?:password|passwd|secret|token)\b\s*[:=]\s*\S+|"
    + r"\b(?:api[-_]?key|client[-_]?secret|access[-_]?token|refresh[-_]?token)\b\s*[:=]\s*\S+|"
    + r"\bauthorization\s*:\s*bearer\s+\S+|"
    + r"\b(?:tacacs-server|radius-server)\b[^\r\n]*?\bkey\s+\S+",
    re.IGNORECASE | re.MULTILINE,
)

_EXPECTED_FINAL_STATE = {
    ExecutionStatus.SUCCESS: ExecutionState.SUCCESS,
    ExecutionStatus.FAILED: ExecutionState.FAILED,
    ExecutionStatus.ROLLED_BACK: ExecutionState.ROLLED_BACK,
    ExecutionStatus.ROLLBACK_FAILED: ExecutionState.ROLLBACK_FAILED,
}

_EXECUTION_STARTED_STATES = {
    ExecutionState.EXECUTING,
    ExecutionState.VERIFYING,
    ExecutionState.SUCCESS,
    ExecutionState.ROLLBACK_REQUIRED,
    ExecutionState.ROLLED_BACK,
    ExecutionState.ROLLBACK_FAILED,
}

_RECOVERY_STATES = {
    ExecutionState.ROLLBACK_REQUIRED,
    ExecutionState.ROLLED_BACK,
    ExecutionState.ROLLBACK_FAILED,
}


def _validate_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be non-empty.")

    if "\x00" in value:
        raise ValueError(f"Invalid {field}.")

    return value.strip()


def _validate_component(value, field):
    value = _validate_text(value, field)

    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value) is None:
        raise ValueError(f"Invalid {field}.")

    return value


def _validate_hash(value, field):
    if (
        not isinstance(value, str)
        or _HASH_PATTERN.fullmatch(value) is None
    ):
        raise ValueError(f"Invalid {field}.")

    return value.lower()


def _parse_timestamp(value, field):
    value = _validate_text(value, field)

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise ValueError(f"Invalid {field}.") from exc

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include timezone.")

    return parsed


def _validate_error(value, field):
    if value is None:
        return None

    value = _validate_text(value, field)

    if len(value) > 2000:
        value = value[:2000]

    if _SENSITIVE_ERROR_PATTERN.search(value):
        return "[REDACTED: potentially sensitive error content]"

    return value


def _validate_approval(approval, result):
    if not isinstance(approval, RemediationApproval):
        raise TypeError("approval must be a RemediationApproval.")

    if approval.schema_version != "1.0":
        raise ValueError("Unsupported approval schema.")

    if approval.device != result.device:
        raise ValueError("Approval device does not match execution.")

    if approval.run_id != result.run_id:
        raise ValueError("Approval Run ID does not match execution.")

    approved_by = _validate_text(
        approval.approved_by,
        "approved_by",
    )

    approved_at = _parse_timestamp(
        approval.approved_at,
        "approved_at",
    )

    expires_at = _parse_timestamp(
        approval.expires_at,
        "expires_at",
    )

    if expires_at <= approved_at:
        raise ValueError("Invalid approval expiration.")

    return {
        "schema_version": approval.schema_version,
        "approved_by": approved_by,
        "approved_at": approval.approved_at,
        "expires_at": approval.expires_at,
    }


def _validate_execution_result(result):
    if not isinstance(result, ExecutionResult):
        raise TypeError("result must be an ExecutionResult.")

    if not isinstance(result.status, ExecutionStatus):
        raise ValueError("Invalid execution status.")

    if not isinstance(result.state_history, tuple):
        raise TypeError("state_history must be a tuple.")

    if (
        not result.state_history
        or result.state_history[0] != ExecutionState.PENDING
    ):
        raise ValueError("Invalid execution state history.")

    if any(
        not isinstance(state, ExecutionState)
        for state in result.state_history
    ):
        raise ValueError("Invalid execution state.")

    if result.state_history[-1] != _EXPECTED_FINAL_STATE[result.status]:
        raise ValueError("Execution status and final state mismatch.")

    if (
        not isinstance(result.applied_actions, int)
        or isinstance(result.applied_actions, bool)
        or result.applied_actions < 0
    ):
        raise ValueError("Invalid applied action count.")

    device = _validate_component(result.device, "device")
    run_id = _validate_component(result.run_id, "run_id")

    if result.backup_id is None:
        if result.backup_path is not None:
            raise ValueError("Backup path exists without backup ID.")

    else:
        _validate_component(result.backup_id, "backup_id")
        _validate_text(result.backup_path, "backup_path")

    final_hash = (
        _validate_hash(result.final_sha256, "final_sha256")
        if result.final_sha256 is not None
        else None
    )

    error = _validate_error(result.error, "error")
    recovery_error = _validate_error(
        result.recovery_error,
        "recovery_error",
    )

    if result.status == ExecutionStatus.SUCCESS:
        if error is not None or recovery_error is not None:
            raise ValueError("Successful execution cannot contain errors.")

        if final_hash is None:
            raise ValueError("Successful execution requires final SHA-256.")

    elif result.status == ExecutionStatus.FAILED:
        if error is None:
            raise ValueError("Failed execution requires an error.")

    elif result.status == ExecutionStatus.ROLLED_BACK:
        if error is None or recovery_error is not None:
            raise ValueError("Invalid rolled-back execution result.")

        if final_hash is None:
            raise ValueError("Verified rollback requires final SHA-256.")

    elif result.status == ExecutionStatus.ROLLBACK_FAILED:
        if error is None or recovery_error is None:
            raise ValueError("Rollback failure requires both errors.")

    return {
        "device": device,
        "run_id": run_id,
        "status": result.status.value,
        "states": [state.value for state in result.state_history],
        "applied_actions": result.applied_actions,
        "backup_id": result.backup_id,
        "backup_path": result.backup_path,
        "final_sha256": final_hash,
        "error": error,
        "recovery_error": recovery_error,
    }


def build_execution_report(
    result,
    approval,
    *,
    execution_id,
    started_at,
    finished_at,
    allow_invalid_approval=False,
):
    """Build a validated execution report without exposing commands."""

    execution_id = _validate_component(
        execution_id,
        "execution_id",
    )

    result_data = _validate_execution_result(result)

    try:
        approval_data = _validate_approval(approval, result)

        approval_hashes = {
            "plan_sha256": _validate_hash(
                approval.plan_sha256,
                "plan_sha256",
            ),
            "desired_sha256": _validate_hash(
                approval.desired_sha256,
                "desired_sha256",
            ),
            "initial_actual_sha256": _validate_hash(
                approval.actual_sha256,
                "actual_sha256",
            ),
        }

        approval_data["metadata_status"] = "structurally_valid"

    except (TypeError, ValueError, AttributeError):
        if not allow_invalid_approval:
            raise

        approval_data = {
            "schema_version": None,
            "approved_by": None,
            "approved_at": None,
            "expires_at": None,
            "metadata_status": (
                "invalid"
                if isinstance(approval, RemediationApproval)
                else "unavailable"
            ),
        }

        approval_hashes = {
            "plan_sha256": None,
            "desired_sha256": None,
            "initial_actual_sha256": None,
        }

    started = _parse_timestamp(started_at, "started_at")
    finished = _parse_timestamp(finished_at, "finished_at")

    if finished < started:
        raise ValueError("finished_at cannot precede started_at.")

    execution_started = any(
        state in _EXECUTION_STARTED_STATES
        for state in result.state_history
    )

    recovery_performed = any(
        state in _RECOVERY_STATES
        for state in result.state_history
    )

    if result.status == ExecutionStatus.ROLLED_BACK:
        recovery_verified = True
    elif result.status == ExecutionStatus.ROLLBACK_FAILED:
        recovery_verified = False
    else:
        recovery_verified = None

    return {
        "schema_version": SCHEMA_VERSION,
        "execution": {
            "execution_id": execution_id,
            "device": result_data["device"],
            "run_id": result_data["run_id"],
            "started_at": started_at,
            "finished_at": finished_at,
        },
        "approval": approval_data,
        "backup": {
            "backup_id": result_data["backup_id"],
            "backup_path": result_data["backup_path"],
        },
        "hashes": {
            **approval_hashes,
            "final_sha256": result_data["final_sha256"],
        },
        "result": {
            "status": result_data["status"],
            "applied_actions": result_data["applied_actions"],
            "execution_started": execution_started,
            "recovery_performed": recovery_performed,
            "recovery_verified": recovery_verified,
            "error": result_data["error"],
            "recovery_error": result_data["recovery_error"],
        },
        "state_history": result_data["states"],
    }


def serialize_execution_report(report):
    """Serialize an execution report into deterministic JSON."""

    if not isinstance(report, dict):
        raise TypeError("report must be a dictionary.")

    content = json.dumps(
        report,
        indent=2,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
    ) + "\n"

    if _SENSITIVE_ERROR_PATTERN.search(content):
        raise ValueError(
            "Execution report contains potentially sensitive content."
        )

    return content


def write_execution_report(report, output_path):
    """Create a private report without overwriting existing files."""

    path = Path(output_path).expanduser()

    if path.name in {"", ".", ".."}:
        raise ValueError("Invalid execution report filename.")

    if path.parent.is_symlink():
        raise ValueError("Report parent cannot be a symlink.")

    try:
        parent = path.parent.resolve(strict=True)
    except OSError as exc:
        raise ValueError(
            "Execution report parent must already exist."
        ) from exc

    if not parent.is_dir():
        raise ValueError("Execution report parent must be a directory.")

    target = parent / path.name
    content = serialize_execution_report(report)

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL

    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW

    try:
        descriptor = os.open(target, flags, 0o600)
    except OSError:
        raise

    try:
        with os.fdopen(
            descriptor,
            "w",
            encoding="utf-8",
        ) as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())

    except Exception:
        target.unlink(missing_ok=True)
        raise

    return target
