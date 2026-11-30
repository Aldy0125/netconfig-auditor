"""Allowlist policy for safe FRR remediation planning."""

from dataclasses import dataclass
from enum import StrEnum
import re


class RemediationOperation(StrEnum):
    ADD = "add"
    REMOVE = "remove"


class PolicyStatus(StrEnum):
    ALLOWED = "allowed"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class PolicyDecision:
    status: PolicyStatus
    reason: str

    @property
    def allowed(self) -> bool:
        return self.status == PolicyStatus.ALLOWED


@dataclass(frozen=True, slots=True)
class RemediationPolicy:
    """Exact-command allowlist for remediation planning."""

    allowed_add_commands: frozenset[str]
    allowed_remove_commands: frozenset[str]
    allowed_paths: frozenset[tuple[str, ...]] = frozenset({()})
    require_approval: bool = True

    BLOCK_PREFIXES = (
        "interface ",
        "router ",
        "route-map ",
        "vrf ",
        "address-family ",
        "key chain ",
        "line vty",
        "segment-routing",
        "mpls ldp",
        "l2vpn",
        "evpn",
        "pbr-map ",
        "nexthop-group ",
        "link-params",
        "policy-map ",
        "class-map ",
        "pseudowire ",
        "vni ",
    )

    FORBIDDEN_CHARACTERS = (
        "\n", "\r", "\x00", ";", "|", "&",
        "$", "`", "<", ">", "\\", "'", '"',
    )

    CONTROL_COMMANDS = {
        "end",
        "exit",
        "configure terminal",
        "write",
        "write memory",
        "reload",
    }

    SENSITIVE_COMMAND_PATTERN = re.compile(
        r"\b(?:password|passwd|secret|token)\s+"
        r"(?:[0-9]+\s+)?\S+|"
        r"\bsnmp-server\s+community\s+\S+|"
        r"\bsnmp-server\s+user\b|"
        r"\b(?:private[-_]key|key-string|authentication-key|"
        r"message-digest-key|pre-shared-key|psk)\s+\S+|"
        r"^\s*(?:tacacs-server|radius-server)\b.*\bkey\s+\S+",
        re.IGNORECASE,
    )

    def __post_init__(self):
        if not isinstance(self.allowed_add_commands, frozenset):
            raise TypeError("allowed_add_commands must be a frozenset.")

        if not isinstance(self.allowed_remove_commands, frozenset):
            raise TypeError("allowed_remove_commands must be a frozenset.")

        if not isinstance(self.allowed_paths, frozenset):
            raise TypeError("allowed_paths must be a frozenset.")

        if not isinstance(self.require_approval, bool):
            raise TypeError("require_approval must be a boolean.")

        for command in (
            self.allowed_add_commands | self.allowed_remove_commands
        ):
            self._validate_command(command)

        for path in self.allowed_paths:
            if (
                not isinstance(path, tuple)
                or any(
                    not isinstance(item, str) or not item.strip()
                    for item in path
                )
            ):
                raise ValueError("Invalid allowed configuration path.")

    @classmethod
    def _validate_command(cls, command, *, reject_sensitive=True):
        if not isinstance(command, str) or not command.strip():
            raise ValueError("Command must be a non-empty string.")

        if (
            command != command.strip()
            or any(char in command for char in cls.FORBIDDEN_CHARACTERS)
        ):
            raise ValueError("Unsafe command format.")

        if (
            reject_sensitive
            and cls.SENSITIVE_COMMAND_PATTERN.search(command)
        ):
            raise ValueError(
                "Credential-bearing command is not allowed."
            )

        normalized = command.casefold()

        if normalized in cls.CONTROL_COMMANDS:
            raise ValueError("Control command is not allowed.")

        if normalized.startswith(cls.BLOCK_PREFIXES):
            raise ValueError(
                "Block-level commands are not allowed by global policy."
            )

        if normalized.startswith((
            "do ",
            "copy ",
            "delete ",
            "shutdown",
            "clear ",
            "debug ",
        )):
            raise ValueError("Privileged command is not allowed.")

    def evaluate(
        self,
        operation: RemediationOperation,
        path: tuple[str, ...],
        command: str,
    ) -> PolicyDecision:

        if not isinstance(operation, RemediationOperation):
            raise TypeError("Invalid remediation operation.")

        if not isinstance(path, tuple):
            raise TypeError("Configuration path must be a tuple.")

        self._validate_command(
            command,
            reject_sensitive=False,
        )

        if self.SENSITIVE_COMMAND_PATTERN.search(command):
            return PolicyDecision(
                PolicyStatus.BLOCKED,
                "Credential-bearing command is excluded from remediation.",
            )

        if path not in self.allowed_paths:
            return PolicyDecision(
                PolicyStatus.BLOCKED,
                "Configuration context is not allowlisted.",
            )

        allowed = (
            self.allowed_add_commands
            if operation == RemediationOperation.ADD
            else self.allowed_remove_commands
        )

        if command not in allowed:
            return PolicyDecision(
                PolicyStatus.BLOCKED,
                "Command is not present in the operation allowlist.",
            )

        return PolicyDecision(
            PolicyStatus.ALLOWED,
            "Exact command and configuration context are allowlisted.",
        )
