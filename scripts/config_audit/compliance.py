"""Configuration compliance scoring for NetConfig Auditor."""

from dataclasses import dataclass

from scripts.config_audit.drift_detector import analyze_drift
from scripts.config_audit.models import (
    AuditStatus,
    ConfigChange,
    NormalizedConfig,
)


@dataclass(frozen=True, slots=True)
class ComplianceReport:
    """Structured configuration compliance evaluation."""

    status: AuditStatus
    score: float

    desired_entries: int
    actual_entries: int
    exact_matches: int

    added: int
    removed: int
    modified: int

    desired_sha256: str
    actual_sha256: str

    changes: tuple[ConfigChange, ...]

    @property
    def total_changes(self) -> int:
        return self.added + self.removed + self.modified

    @property
    def is_compliant(self) -> bool:
        return self.status == AuditStatus.COMPLIANT


def evaluate_compliance(
    desired: NormalizedConfig,
    actual: NormalizedConfig,
) -> ComplianceReport:
    """
    Calculate configuration compliance score.

    Formula:
        score = exact_matches / max(desired_entries, actual_entries) * 100

    Exact matches are calculated as:
        desired_entries - removed - modified

    Additional commands reduce the score through the denominator.

    Both configurations being empty is rejected because an empty
    comparison cannot establish meaningful compliance.
    """

    if not isinstance(desired, NormalizedConfig):
        raise TypeError("desired must be a NormalizedConfig.")

    if not isinstance(actual, NormalizedConfig):
        raise TypeError("actual must be a NormalizedConfig.")

    desired_count = len(desired.entries)
    actual_count = len(actual.entries)

    denominator = max(desired_count, actual_count)

    if denominator == 0:
        raise ValueError(
            "Cannot evaluate compliance of two empty configurations."
        )

    drift = analyze_drift(desired, actual)
    counts = drift.change_counts

    removed = counts["removed"]
    modified = counts["modified"]
    added = counts["added"]

    exact_matches = max(
        0,
        desired_count - removed - modified,
    )

    score = round(
        (exact_matches / denominator) * 100,
        2,
    )

    return ComplianceReport(
        status=drift.status,
        score=score,
        desired_entries=desired_count,
        actual_entries=actual_count,
        exact_matches=exact_matches,
        added=added,
        removed=removed,
        modified=modified,
        desired_sha256=drift.desired_sha256,
        actual_sha256=drift.actual_sha256,
        changes=drift.changes,
    )
