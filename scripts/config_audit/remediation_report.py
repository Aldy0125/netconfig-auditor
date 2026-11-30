"""Secure JSON reports for non-executing remediation plans."""

import json
import re

from datetime import datetime, timezone
from pathlib import Path

from scripts.config_audit.remediation import RemediationPlan
from scripts.config_audit.remediation_policy import (
    RemediationPolicy,
)


SCHEMA_VERSION = "1.0"


def _validate_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be non-empty.")

    if "\x00" in value:
        raise ValueError(f"Invalid {field}.")

    return value.strip()


def _validate_component(value, field):
    value = _validate_text(value, field)

    if (
        value in {".", ".."}
        or "/" in value
        or "\\" in value
    ):
        raise ValueError(f"Invalid {field}.")

    return value


def _validate_hash(value, field):
    if (
        not isinstance(value, str)
        or re.fullmatch(r"[0-9a-fA-F]{64}", value) is None
    ):
        raise ValueError(f"Invalid {field}.")

    return value.lower()


def _validate_timestamp(value):
    if value is None:
        return datetime.now(timezone.utc).isoformat()

    value = _validate_text(value, "generated_at")

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise ValueError("Invalid timestamp.") from exc

    if parsed.tzinfo is None:
        raise ValueError("Timestamp must include timezone.")

    return value


def build_remediation_report(
    plan,
    *,
    run_id,
    device,
    desired_source,
    actual_source,
    generated_at=None,
):
    """Build a secure JSON report without executing remediation."""

    if not isinstance(plan, RemediationPlan):
        raise TypeError("plan must be a RemediationPlan.")

    run_id = _validate_component(run_id, "run_id")
    device = _validate_component(device, "device")

    desired_source = _validate_text(
        desired_source, "desired_source"
    )
    actual_source = _validate_text(
        actual_source, "actual_source"
    )

    generated_at = _validate_timestamp(generated_at)

    desired_hash = _validate_hash(
        plan.desired_sha256, "desired_sha256"
    )
    actual_hash = _validate_hash(
        plan.actual_sha256, "actual_sha256"
    )

    actions = []

    for action in plan.actions:
        allowed = action.policy_decision.allowed

        sensitive = (
            RemediationPolicy.SENSITIVE_COMMAND_PATTERN.search(
                action.command
            )
            is not None
        )

        if allowed and sensitive:
            raise ValueError(
                "Sensitive command cannot be included as allowed."
            )

        actions.append({
            "operation": action.operation.value,
            "change_type": action.change_type.value,
            "path": list(action.path),
            "command": action.command if allowed else None,
            "command_redacted": not allowed,
            "policy": {
                "status": action.policy_decision.status.value,
                "reason": action.policy_decision.reason,
            },
        })

    return {
        "schema_version": SCHEMA_VERSION,
        "remediation": {
            "run_id": run_id,
            "device": device,
            "generated_at": generated_at,
            "desired_source": desired_source,
            "actual_source": actual_source,
        },
        "result": {
            "status": plan.status.value,
            "total_actions": plan.total_actions,
            "blocked_actions": plan.blocked_actions,
            "requires_approval": plan.requires_approval,
            "execution_enabled": False,
        },
        "hashes": {
            "desired_sha256": desired_hash,
            "actual_sha256": actual_hash,
        },
        "actions": actions,
    }


def serialize_remediation_report(report):
    """Serialize report into deterministic JSON."""

    if not isinstance(report, dict):
        raise TypeError("report must be a dictionary.")

    return json.dumps(
        report,
        indent=2,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
    ) + "\n"


def write_remediation_report(report, output_path):
    """Create a report without overwriting an existing file."""

    path = Path(output_path)

    if not path.parent.is_dir():
        raise ValueError(
            "Report parent directory must already exist."
        )

    content = serialize_remediation_report(report)

    with path.open("x", encoding="utf-8") as file:
        file.write(content)

    return path
