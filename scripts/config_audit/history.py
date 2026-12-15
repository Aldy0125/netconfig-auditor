"""Read-only audit history discovery and validation."""

from dataclasses import dataclass, replace
from datetime import datetime
import json
import math
import re
from pathlib import Path


class AuditHistoryError(ValueError):
    """Raised when an audit history report is invalid."""


class AuditRunConflict(AuditHistoryError):
    """Reports with the same device and run ID contradict each other."""


@dataclass(frozen=True, slots=True)
class AuditHistoryChange:
    change_type: str
    path: tuple[str, ...]
    command: str
    line_number: int
    previous_command: str | None


@dataclass(frozen=True, slots=True)
class AuditHistoryRecord:
    report_path: str
    schema_version: str
    run_id: str
    device: str
    generated_at: datetime
    evidence_source: str
    status: str
    compliance_score_percent: float
    desired_entries: int
    actual_entries: int
    exact_matches: int
    total_changes: int
    added: int
    removed: int
    modified: int
    desired_sha256: str
    actual_sha256: str
    evidence_raw_sha256: str | None
    evidence_size_bytes: int | None
    changes: tuple[AuditHistoryChange, ...]


def _same_result(first: AuditHistoryRecord, second: AuditHistoryRecord) -> bool:
    """Compare every field except export metadata and missing legacy integrity."""
    if first.evidence_raw_sha256 is not None and second.evidence_raw_sha256 is not None:
        if (first.evidence_raw_sha256, first.evidence_size_bytes) != (
            second.evidence_raw_sha256, second.evidence_size_bytes
        ):
            return False
    return replace(
        first,
        report_path=second.report_path,
        schema_version=second.schema_version,
        generated_at=second.generated_at,
        evidence_raw_sha256=second.evidence_raw_sha256,
        evidence_size_bytes=second.evidence_size_bytes,
    ) == second


def unique_runs(records: list[AuditHistoryRecord]) -> list[AuditHistoryRecord]:
    """Count each device/run once, retaining the richest compatible report.

    A re-export can change the format, path and generation timestamp. It
    cannot change the evidence, comparison or result. Separate run IDs
    remain addressable even when the same capture was analysed again.
    """
    chosen: dict[tuple[str, str], AuditHistoryRecord] = {}
    for record in records:
        key = (record.device, record.run_id)
        other = chosen.get(key)
        if other is None:
            chosen[key] = record
            continue

        if not _same_result(other, record):
            raise AuditRunConflict(
                f"Conflicting reports for {key[0]} / {key[1]}."
            )
        chosen[key] = max(
            (other, record),
            key=lambda r: (
                r.schema_version == "1.1", r.evidence_raw_sha256 is not None,
                r.generated_at, r.report_path,
            ),
        )

    return sorted(chosen.values(), key=lambda r: r.generated_at, reverse=True)


def _mapping(value, name):
    if not isinstance(value, dict):
        raise AuditHistoryError(f"{name} must be an object.")
    return value


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise AuditHistoryError(f"{name} must be a non-empty string.")
    return value.strip()


def _integer(value, name):
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value < 0
    ):
        raise AuditHistoryError(
            f"{name} must be a non-negative integer."
        )
    return value


def _hash(value, name):
    value = _text(value, name)

    if not re.fullmatch(r"[0-9a-fA-F]{64}", value):
        raise AuditHistoryError(f"{name} must be a SHA-256 hash.")

    return value.lower()


def _timestamp(value):
    value = _text(value, "generated_at")

    if value.endswith("Z"):
        value = value[:-1] + "+00:00"

    try:
        result = datetime.fromisoformat(value)
    except ValueError as exc:
        raise AuditHistoryError(
            "generated_at must be valid ISO 8601."
        ) from exc

    if result.tzinfo is None or result.utcoffset() is None:
        raise AuditHistoryError(
            "generated_at must include a timezone."
        )

    return result


def _parse_change(raw, index):
    raw = _mapping(raw, f"changes[{index}]")

    change_type = _text(
        raw.get("change_type"),
        f"changes[{index}].change_type"
    ).lower()

    if change_type not in {"added", "removed", "modified"}:
        raise AuditHistoryError(
            f"Unsupported change type: {change_type}"
        )

    path = raw.get("path")

    if (
        not isinstance(path, list)
        or any(
            not isinstance(item, str) or not item.strip()
            for item in path
        )
    ):
        raise AuditHistoryError(
            f"changes[{index}].path must be a string list."
        )

    previous = raw.get("previous_command")

    if previous is not None:
        previous = _text(
            previous,
            f"changes[{index}].previous_command"
        )

    return AuditHistoryChange(
        change_type=change_type,
        path=tuple(path),
        command=_text(
            raw.get("command"),
            f"changes[{index}].command"
        ),
        line_number=_integer(
            raw.get("line_number"),
            f"changes[{index}].line_number"
        ),
        previous_command=previous,
    )


def _parse_report(report, report_path):
    report = _mapping(report, "report")

    schema = _text(
        report.get("schema_version"),
        "schema_version"
    )

    if schema not in {"1.0", "1.1"}:
        raise AuditHistoryError(
            f"Unsupported report schema: {schema}"
        )

    audit = _mapping(report.get("audit"), "audit")
    config = _mapping(
        report.get("configuration"), "configuration"
    )
    result = _mapping(report.get("result"), "result")
    hashes = _mapping(report.get("hashes"), "hashes")

    run_id = _text(audit.get("run_id"), "run_id")
    device = _text(audit.get("device"), "device")
    generated_at = _timestamp(audit.get("generated_at"))
    evidence_source = _text(
        audit.get("evidence_source"),
        "evidence_source"
    )

    status = _text(result.get("status"), "status").lower()

    if status not in {"compliant", "drift", "invalid"}:
        raise AuditHistoryError(
            f"Unsupported audit status: {status}"
        )

    score = result.get("compliance_score_percent")

    if (
        isinstance(score, bool)
        or not isinstance(score, (int, float))
        or not math.isfinite(score)
        or not 0 <= score <= 100
    ):
        raise AuditHistoryError(
            "Invalid compliance_score_percent."
        )

    desired_entries = _integer(
        config.get("desired_entries"), "desired_entries"
    )
    actual_entries = _integer(
        config.get("actual_entries"), "actual_entries"
    )
    exact_matches = _integer(
        config.get("exact_matches"), "exact_matches"
    )

    if exact_matches > min(desired_entries, actual_entries):
        raise AuditHistoryError("Invalid exact_matches count.")

    total = _integer(
        result.get("total_changes"), "total_changes"
    )

    counts = _mapping(
        result.get("change_counts"), "change_counts"
    )

    added = _integer(counts.get("added"), "added")
    removed = _integer(counts.get("removed"), "removed")
    modified = _integer(counts.get("modified"), "modified")

    if total != added + removed + modified:
        raise AuditHistoryError(
            "Total changes do not match change counts."
        )

    raw_changes = report.get("changes")

    if not isinstance(raw_changes, list):
        raise AuditHistoryError("changes must be a list.")

    changes = tuple(
        _parse_change(change, index)
        for index, change in enumerate(raw_changes)
    )

    if len(changes) != total:
        raise AuditHistoryError(
            "Change details do not match total changes."
        )

    actual_counts = {
        kind: sum(
            change.change_type == kind for change in changes
        )
        for kind in ("added", "removed", "modified")
    }

    if actual_counts != {
        "added": added,
        "removed": removed,
        "modified": modified,
    }:
        raise AuditHistoryError(
            "Change details do not match change counts."
        )

    integrity = report.get("evidence_integrity")

    if schema == "1.1" and integrity is None:
        raise AuditHistoryError(
            "Schema 1.1 requires evidence_integrity."
        )

    raw_sha256 = None
    evidence_size = None

    if integrity is not None:
        integrity = _mapping(
            integrity, "evidence_integrity"
        )
        raw_sha256 = _hash(
            integrity.get("raw_sha256"),
            "evidence_integrity.raw_sha256"
        )
        evidence_size = _integer(
            integrity.get("size_bytes"),
            "evidence_integrity.size_bytes"
        )

    return AuditHistoryRecord(
        report_path=report_path,
        schema_version=schema,
        run_id=run_id,
        device=device,
        generated_at=generated_at,
        evidence_source=evidence_source,
        status=status,
        compliance_score_percent=float(score),
        desired_entries=desired_entries,
        actual_entries=actual_entries,
        exact_matches=exact_matches,
        total_changes=total,
        added=added,
        removed=removed,
        modified=modified,
        desired_sha256=_hash(
            hashes.get("desired_sha256"),
            "desired_sha256"
        ),
        actual_sha256=_hash(
            hashes.get("actual_sha256"),
            "actual_sha256"
        ),
        evidence_raw_sha256=raw_sha256,
        evidence_size_bytes=evidence_size,
        changes=changes,
    )


class AuditHistoryRepository:
    """Read-only repository for historical JSON audit reports."""

    def __init__(self, reports_root: str | Path):
        self.reports_root = Path(
            reports_root
        ).expanduser().resolve()

    def list_records(
        self,
        *,
        device: str | None = None,
        status: str | None = None,
    ) -> list[AuditHistoryRecord]:

        if device is not None:
            device = _text(device, "device")

        if status is not None:
            status = _text(status, "status").lower()

            if status not in {
                "compliant", "drift", "invalid"
            }:
                raise ValueError("Unsupported status filter.")

        if not self.reports_root.exists():
            return []

        if not self.reports_root.is_dir():
            raise AuditHistoryError(
                "Reports root must be a directory."
            )

        paths = sorted(
            (
                path for path in self.reports_root.rglob("*.json")
                if path.is_file() and not path.is_symlink()
            ),
            key=lambda path: path.as_posix(),
        )

        records = []

        for path in paths:
            relative_path = path.relative_to(
                self.reports_root
            ).as_posix()

            try:
                content = path.read_text(encoding="utf-8")
                report = json.loads(content)

                # Ignore valid JSON documents that are not audit reports.
                # Once an audit signature is present, strict validation applies.
                evidence_namespaces = {"experiments", "recovery"}

                if relative_path.split("/", 1)[0] in evidence_namespaces:
                    continue

                if (
                    isinstance(report, dict)
                    and not any(
                        key in report
                        for key in (
                            "schema_version",
                            "audit",
                            "configuration",
                            "result",
                            "hashes",
                        )
                    )
                ):
                    continue

                record = _parse_report(report, relative_path)

            except (OSError, UnicodeError, json.JSONDecodeError,
                    AuditHistoryError) as exc:
                raise AuditHistoryError(
                    f"Invalid audit report {relative_path}: {exc}"
                ) from exc

            if device is not None and record.device != device:
                continue

            if status is not None and record.status != status:
                continue

            records.append(record)

        records.sort(
            key=lambda record: record.generated_at,
            reverse=True,
        )

        return records
