"""Deterministic hashing for normalized FRR configurations."""

from hashlib import sha256

from scripts.config_audit.models import NormalizedConfig


CANONICAL_FORMAT_VERSION = "NCA-FRR-CANONICAL-V1"


def canonical_payload(config: NormalizedConfig) -> bytes:
    """Build a versioned, deterministic configuration payload."""

    content = (
        f"{CANONICAL_FORMAT_VERSION}\n"
        f"{config.canonical_text}\n"
    )

    return content.encode("utf-8")


def canonical_sha256(config: NormalizedConfig) -> str:
    """Calculate SHA-256 of the canonical configuration."""

    return sha256(canonical_payload(config)).hexdigest()
