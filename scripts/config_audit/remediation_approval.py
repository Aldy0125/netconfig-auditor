"""Hash-bound operator approval for remediation plans."""

import hashlib
import json
import os

from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path

from scripts.config_audit.remediation import (
    RemediationPlan,
    RemediationPlanStatus,
)


SCHEMA_VERSION = "1.0"


class ApprovalError(ValueError):
    """Raised when remediation approval is invalid."""


@dataclass(frozen=True, slots=True)
class RemediationApproval:
    schema_version: str
    device: str
    run_id: str
    plan_sha256: str
    desired_sha256: str
    actual_sha256: str
    approved_by: str
    approved_at: str
    expires_at: str


def _validate_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ApprovalError(f"{field} must be non-empty.")

    if "\x00" in value:
        raise ApprovalError(f"Invalid {field}.")

    return value.strip()


def _validate_component(value, field):
    value = _validate_text(value, field)

    if (
        value in {".", ".."}
        or "/" in value
        or "\\" in value
    ):
        raise ApprovalError(f"Invalid {field}.")

    return value


def _parse_timestamp(value, field):
    if not isinstance(value, str):
        raise ApprovalError(f"Invalid {field}.")

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise ApprovalError(f"Invalid {field}.") from exc

    if parsed.tzinfo is None:
        raise ApprovalError(
            f"{field} must include timezone."
        )

    return parsed


def _plan_payload(plan):
    if not isinstance(plan, RemediationPlan):
        raise TypeError("plan must be a RemediationPlan.")

    if plan.status != RemediationPlanStatus.READY:
        raise ApprovalError(
            "Only READY remediation plans can be approved."
        )

    if not plan.requires_approval:
        raise ApprovalError(
            "Remediation plan requires explicit approval."
        )

    if plan.total_actions == 0 or plan.blocked_actions != 0:
        raise ApprovalError(
            "Plan must contain only allowed actions."
        )

    actions = []

    for action in plan.actions:
        if not action.policy_decision.allowed:
            raise ApprovalError(
                "Blocked action cannot be approved."
            )

        actions.append({
            "operation": action.operation.value,
            "change_type": action.change_type.value,
            "path": list(action.path),
            "command": action.command,
            "policy_status": action.policy_decision.status.value,
            "policy_reason": action.policy_decision.reason,
        })

    return {
        "status": plan.status.value,
        "desired_sha256": plan.desired_sha256,
        "actual_sha256": plan.actual_sha256,
        "requires_approval": plan.requires_approval,
        "actions": actions,
    }


def calculate_plan_sha256(plan):
    """Calculate deterministic fingerprint of a remediation plan."""

    payload = _plan_payload(plan)

    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

    return hashlib.sha256(canonical).hexdigest()


def create_approval(
    plan,
    *,
    device,
    run_id,
    approved_by,
    ttl_minutes=15,
    approved_at=None,
):
    """Create an approval bound to an exact remediation plan."""

    device = _validate_component(device, "device")
    run_id = _validate_component(run_id, "run_id")
    approved_by = _validate_text(approved_by, "approved_by")

    if (
        not isinstance(ttl_minutes, int)
        or isinstance(ttl_minutes, bool)
        or not 1 <= ttl_minutes <= 60
    ):
        raise ApprovalError(
            "Approval TTL must be between 1 and 60 minutes."
        )

    if approved_at is None:
        timestamp = datetime.now(timezone.utc)
    else:
        timestamp = _parse_timestamp(
            approved_at,
            "approved_at",
        )

    if timestamp.utcoffset() != timedelta(0):
        raise ApprovalError(
            "Approval timestamp must use UTC."
        )

    expires = timestamp + timedelta(minutes=ttl_minutes)

    return RemediationApproval(
        schema_version=SCHEMA_VERSION,
        device=device,
        run_id=run_id,
        plan_sha256=calculate_plan_sha256(plan),
        desired_sha256=plan.desired_sha256,
        actual_sha256=plan.actual_sha256,
        approved_by=approved_by,
        approved_at=timestamp.isoformat(),
        expires_at=expires.isoformat(),
    )


def verify_approval(
    approval,
    plan,
    *,
    device,
    run_id,
    now=None,
):
    """Verify approval against the exact current remediation plan."""

    if not isinstance(approval, RemediationApproval):
        raise TypeError(
            "approval must be a RemediationApproval."
        )

    device = _validate_component(device, "device")
    run_id = _validate_component(run_id, "run_id")

    if approval.schema_version != SCHEMA_VERSION:
        raise ApprovalError("Unsupported approval schema.")

    if approval.device != device:
        raise ApprovalError("Approval device mismatch.")

    if approval.run_id != run_id:
        raise ApprovalError("Approval run ID mismatch.")

    if approval.desired_sha256 != plan.desired_sha256:
        raise ApprovalError("Desired configuration changed.")

    if approval.actual_sha256 != plan.actual_sha256:
        raise ApprovalError("Actual configuration changed.")

    if approval.plan_sha256 != calculate_plan_sha256(plan):
        raise ApprovalError("Remediation plan has changed.")

    approved_at = _parse_timestamp(
        approval.approved_at,
        "approved_at",
    )

    expires_at = _parse_timestamp(
        approval.expires_at,
        "expires_at",
    )

    if expires_at <= approved_at:
        raise ApprovalError("Invalid approval expiration.")

    current = (
        datetime.now(timezone.utc)
        if now is None
        else _parse_timestamp(now, "current_time")
    )

    if current < approved_at:
        raise ApprovalError("Approval timestamp is in the future.")

    if current >= expires_at:
        raise ApprovalError("Approval has expired.")

    return True


def serialize_approval(approval):
    if not isinstance(approval, RemediationApproval):
        raise TypeError("Invalid approval object.")

    return json.dumps(
        {
            "schema_version": approval.schema_version,
            "device": approval.device,
            "run_id": approval.run_id,
            "plan_sha256": approval.plan_sha256,
            "desired_sha256": approval.desired_sha256,
            "actual_sha256": approval.actual_sha256,
            "approved_by": approval.approved_by,
            "approved_at": approval.approved_at,
            "expires_at": approval.expires_at,
        },
        indent=2,
        sort_keys=True,
    ) + "\n"


def write_approval(approval, output_path):
    """Write approval using exclusive creation and private permissions."""

    path = Path(output_path)

    if not path.parent.is_dir():
        raise ApprovalError(
            "Approval parent directory must exist."
        )

    content = serialize_approval(approval)

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL

    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW

    descriptor = os.open(
        path,
        flags,
        0o600,
    )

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
        path.unlink(missing_ok=True)
        raise

    return path
