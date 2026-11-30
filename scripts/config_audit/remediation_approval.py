"""Hash-bound operator approval for remediation plans."""

import hashlib
import json
import os
import re
import stat

from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path

from scripts.config_audit.remediation import (
    RemediationPlan,
    RemediationPlanStatus,
)


SCHEMA_VERSION = "1.0"
MAX_APPROVAL_FILE_BYTES = 64 * 1024

_APPROVAL_FIELDS = frozenset({
    "schema_version",
    "device",
    "run_id",
    "plan_sha256",
    "desired_sha256",
    "actual_sha256",
    "approved_by",
    "approved_at",
    "expires_at",
})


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


def _parse_utc_timestamp(value, field):
    parsed = _parse_timestamp(value, field)

    if parsed.utcoffset() != timedelta(0):
        raise ApprovalError(f"{field} must use UTC.")

    return parsed


def _validate_approval_record(approval):
    """Validate every field of an approval record."""

    if not isinstance(approval, RemediationApproval):
        raise TypeError("approval must be a RemediationApproval.")

    if approval.schema_version != SCHEMA_VERSION:
        raise ApprovalError("Unsupported approval schema.")

    for field in ("device", "run_id"):
        value = getattr(approval, field)
        if _validate_component(value, field) != value:
            raise ApprovalError(f"Non-canonical {field}.")

    approved_by = _validate_text(
        approval.approved_by,
        "approved_by",
    )
    if approved_by != approval.approved_by:
        raise ApprovalError("Non-canonical approved_by.")

    for field in (
        "plan_sha256",
        "desired_sha256",
        "actual_sha256",
    ):
        value = getattr(approval, field)
        if (
            not isinstance(value, str)
            or re.fullmatch(r"[0-9a-f]{64}", value) is None
        ):
            raise ApprovalError(f"Invalid {field}.")

    approved_at = _parse_utc_timestamp(
        approval.approved_at,
        "approved_at",
    )
    expires_at = _parse_utc_timestamp(
        approval.expires_at,
        "expires_at",
    )

    lifetime = expires_at - approved_at

    if not timedelta(minutes=1) <= lifetime <= timedelta(minutes=60):
        raise ApprovalError(
            "Approval lifetime must be between 1 and 60 minutes."
        )

    return approved_at, expires_at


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

    _validate_approval_record(approval)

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

    _validate_approval_record(approval)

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


def _reject_duplicate_json_keys(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ApprovalError(
                "Duplicate JSON keys are not allowed."
            )
        result[key] = value

    return result


def _reject_json_constant(value):
    raise ApprovalError("Invalid JSON numeric constant.")


def load_approval(input_path):
    """Safely load and validate an approval JSON file."""

    try:
        path = Path(input_path)
    except (TypeError, ValueError) as exc:
        raise ApprovalError("Invalid approval file path.") from exc

    if not hasattr(os, "O_NOFOLLOW"):
        try:
            if stat.S_ISLNK(path.lstat().st_mode):
                raise ApprovalError(
                    "Approval symlink is not allowed."
                )
        except OSError as exc:
            raise ApprovalError(
                "Unable to inspect approval file."
            ) from exc

    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)

    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW

    try:
        descriptor = os.open(path, flags)
    except (OSError, ValueError) as exc:
        raise ApprovalError(
            "Unable to open approval file."
        ) from exc

    try:
        metadata = os.fstat(descriptor)

        if not stat.S_ISREG(metadata.st_mode):
            raise ApprovalError(
                "Approval path must reference a regular file."
            )

        if metadata.st_size > MAX_APPROVAL_FILE_BYTES:
            raise ApprovalError(
                "Approval file exceeds size limit."
            )

        with os.fdopen(descriptor, "rb") as stream:
            descriptor = None
            raw = stream.read(MAX_APPROVAL_FILE_BYTES + 1)

        if len(raw) > MAX_APPROVAL_FILE_BYTES:
            raise ApprovalError(
                "Approval file exceeds size limit."
            )

    except ApprovalError:
        raise
    except OSError as exc:
        raise ApprovalError(
            "Unable to read approval file."
        ) from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)

    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ApprovalError(
            "Approval file must contain valid UTF-8."
        ) from exc

    try:
        payload = json.loads(
            content,
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_json_constant,
        )
    except ApprovalError:
        raise
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        raise ApprovalError("Invalid approval JSON.") from exc

    if not isinstance(payload, dict):
        raise ApprovalError(
            "Approval JSON must be an object."
        )

    if set(payload) != _APPROVAL_FIELDS:
        raise ApprovalError(
            "Approval JSON contains missing or unknown fields."
        )

    try:
        approval = RemediationApproval(**payload)
    except TypeError as exc:
        raise ApprovalError(
            "Invalid approval fields."
        ) from exc

    _validate_approval_record(approval)

    return approval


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
