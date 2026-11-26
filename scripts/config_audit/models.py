"""Core data models for NetConfig Auditor configuration auditing."""

from dataclasses import dataclass, field
from enum import StrEnum
import json


class AuditStatus(StrEnum):
    COMPLIANT = "compliant"
    DRIFT = "drift"
    INVALID = "invalid"


class ChangeType(StrEnum):
    ADDED = "added"
    REMOVED = "removed"
    MODIFIED = "modified"


@dataclass(frozen=True, slots=True)
class ConfigEntry:
    """A configuration command with its hierarchical context."""

    path: tuple[str, ...]
    command: str
    kind: str = "command"
    line_number: int = field(default=0, compare=False)

    def canonical_value(self) -> str:
        """Return a deterministic representation of this entry."""
        return json.dumps(
            {
                "kind": self.kind,
                "path": list(self.path),
                "command": self.command,
            },
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )


@dataclass(frozen=True, slots=True)
class NormalizedConfig:
    """Normalized FRR configuration."""

    entries: tuple[ConfigEntry, ...]
    source: str = ""

    @property
    def canonical_lines(self) -> tuple[str, ...]:
        return tuple(entry.canonical_value() for entry in self.entries)

    @property
    def canonical_text(self) -> str:
        return "\n".join(self.canonical_lines)

    @property
    def command_count(self) -> int:
        return sum(entry.kind == "command" for entry in self.entries)


@dataclass(frozen=True, slots=True)
class ConfigChange:
    """A structured configuration difference."""

    change_type: ChangeType
    path: tuple[str, ...]
    command: str
    line_number: int = 0
    previous_command: str | None = None
