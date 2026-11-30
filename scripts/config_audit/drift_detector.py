"""Drift analysis for desired and actual FRR configurations."""

from collections import Counter
from dataclasses import dataclass

from scripts.config_audit.canonical_hash import canonical_sha256
from scripts.config_audit.diff_engine import diff_configs
from scripts.config_audit.models import (
    AuditStatus,
    ChangeType,
    ConfigChange,
    NormalizedConfig,
)


@dataclass(frozen=True, slots=True)
class DriftReport:
    """Structured result of configuration drift analysis."""

    status: AuditStatus
    desired_sha256: str
    actual_sha256: str
    changes: tuple[ConfigChange, ...]

    @property
    def total_changes(self) -> int:
        return len(self.changes)

    @property
    def change_counts(self) -> dict[str, int]:
        counts = Counter(change.change_type.value for change in self.changes)
        return {
            change_type.value: counts.get(change_type.value, 0)
            for change_type in ChangeType
        }

    @property
    def is_compliant(self) -> bool:
        return self.status == AuditStatus.COMPLIANT


def analyze_drift(
    desired: NormalizedConfig,
    actual: NormalizedConfig,
) -> DriftReport:
    """
    Analyze configuration drift.

    Invalid input types raise TypeError instead of being
    incorrectly classified as configuration drift.
    """

    if not isinstance(desired, NormalizedConfig):
        raise TypeError("desired must be a NormalizedConfig.")

    if not isinstance(actual, NormalizedConfig):
        raise TypeError("actual must be a NormalizedConfig.")

    changes = diff_configs(desired, actual)

    status = (
        AuditStatus.COMPLIANT
        if not changes
        else AuditStatus.DRIFT
    )

    return DriftReport(
        status=status,
        desired_sha256=canonical_sha256(desired),
        actual_sha256=canonical_sha256(actual),
        changes=changes,
    )
