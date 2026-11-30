"""JSON audit report generation for NetConfig Auditor."""

import json
from datetime import datetime, timezone
from pathlib import Path

from scripts.config_audit.compliance import ComplianceReport


def _validate_text(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")
    return value.strip()


def _validate_timestamp(value: str) -> str:
    value = _validate_text(value, "generated_at")

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("generated_at must be valid ISO 8601.") from exc

    if parsed.tzinfo is None:
        raise ValueError("generated_at must include a timezone.")

    return value


def build_audit_report(
    compliance: ComplianceReport,
    *,
    run_id: str,
    device: str,
    evidence_source: str,
    evidence_raw_sha256: str | None = None,
    evidence_size_bytes: int | None = None,
    generated_at: str | None = None,
) -> dict:
    """Build a JSON-serializable audit report."""

    if not isinstance(compliance, ComplianceReport):
        raise TypeError("compliance must be a ComplianceReport.")

    run_id = _validate_text(run_id, "run_id")
    device = _validate_text(device, "device")
    evidence_source = _validate_text(
        evidence_source, "evidence_source"
    )

    if generated_at is None:
        generated_at = datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        )

    generated_at = _validate_timestamp(generated_at)

    changes = [
        {
            "change_type": change.change_type.value,
            "path": list(change.path),
            "command": change.command,
            "line_number": change.line_number,
            "previous_command": change.previous_command,
        }
        for change in compliance.changes
    ]

    if (evidence_raw_sha256 is None) != (evidence_size_bytes is None):
        raise ValueError(
            "Evidence SHA-256 and size must be provided together."
        )

    if evidence_raw_sha256 is not None:
        if (
            not isinstance(evidence_raw_sha256, str)
            or len(evidence_raw_sha256) != 64
            or any(
                char not in "0123456789abcdefABCDEF"
                for char in evidence_raw_sha256
            )
        ):
            raise ValueError("Invalid evidence SHA-256.")

        if (
            not isinstance(evidence_size_bytes, int)
            or isinstance(evidence_size_bytes, bool)
            or evidence_size_bytes < 0
        ):
            raise ValueError("Invalid evidence file size.")

    report = {
        "schema_version": "1.1" if evidence_raw_sha256 is not None else "1.0",
        "audit": {
            "run_id": run_id,
            "device": device,
            "generated_at": generated_at,
            "evidence_source": evidence_source,
        },
        "configuration": {
            "desired_entries": compliance.desired_entries,
            "actual_entries": compliance.actual_entries,
            "exact_matches": compliance.exact_matches,
        },
        "result": {
            "status": compliance.status.value,
            "compliance_score_percent": compliance.score,
            "total_changes": compliance.total_changes,
            "change_counts": {
                "added": compliance.added,
                "removed": compliance.removed,
                "modified": compliance.modified,
            },
        },
        "hashes": {
            "desired_sha256": compliance.desired_sha256,
            "actual_sha256": compliance.actual_sha256,
        },
        "changes": changes,
    }

    if evidence_raw_sha256 is not None:
        report["evidence_integrity"] = {
            "raw_sha256": evidence_raw_sha256.lower(),
            "size_bytes": evidence_size_bytes,
        }

    return report


def serialize_audit_report(report: dict) -> str:
    """Serialize an audit report into deterministic JSON text."""

    if not isinstance(report, dict):
        raise TypeError("report must be a dictionary.")

    return json.dumps(
        report,
        indent=2,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
    ) + "\n"


def write_audit_report(
    report: dict,
    output_path: str | Path,
) -> Path:
    """
    Write JSON report without overwriting an existing file.

    Parent directory must already exist.
    """

    path = Path(output_path)
    content = serialize_audit_report(report)

    with path.open("x", encoding="utf-8") as file:
        file.write(content)

    return path
