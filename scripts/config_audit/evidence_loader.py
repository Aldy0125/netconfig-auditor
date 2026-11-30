"""Secure file loading for NetConfig Auditor configuration evidence."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from scripts.config_audit.models import NormalizedConfig
from scripts.config_audit.normalizer import normalize_frr_config


class EvidenceLoadError(ValueError):
    """Raised when configuration evidence cannot be loaded safely."""


@dataclass(frozen=True, slots=True)
class LoadedConfiguration:
    """Loaded configuration with source and integrity metadata."""

    normalized: NormalizedConfig
    source_path: str
    raw_sha256: str
    size_bytes: int
    is_evidence: bool


def load_configuration(
    path: str | Path,
    *,
    evidence: bool = False,
) -> LoadedConfiguration:
    """
    Load and normalize a configuration file.

    Raw file integrity is recorded separately from the
    canonical hash of the normalized configuration.
    """

    if not isinstance(path, (str, Path)):
        raise TypeError("path must be a string or Path.")

    if not isinstance(evidence, bool):
        raise TypeError("evidence must be a boolean.")

    source_path = Path(path)

    if not source_path.is_file():
        raise EvidenceLoadError(
            f"Configuration file does not exist or is not a file: "
            f"{source_path}"
        )

    try:
        raw_content = source_path.read_bytes()
    except OSError as exc:
        raise EvidenceLoadError(
            f"Unable to read configuration file: {source_path}"
        ) from exc

    try:
        content = raw_content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise EvidenceLoadError(
            f"Configuration file is not valid UTF-8: {source_path}"
        ) from exc

    try:
        normalized = normalize_frr_config(
            content,
            evidence=evidence,
            source=str(source_path),
        )
    except (ValueError, TypeError) as exc:
        raise EvidenceLoadError(
            f"Configuration normalization failed: {exc}"
        ) from exc

    return LoadedConfiguration(
        normalized=normalized,
        source_path=str(source_path),
        raw_sha256=sha256(raw_content).hexdigest(),
        size_bytes=len(raw_content),
        is_evidence=evidence,
    )


def load_desired_configuration(
    path: str | Path,
) -> LoadedConfiguration:
    """Load a desired FRR configuration."""

    return load_configuration(path, evidence=False)


def load_running_evidence(
    path: str | Path,
) -> LoadedConfiguration:
    """Load actual FRR running-configuration evidence."""

    return load_configuration(path, evidence=True)
