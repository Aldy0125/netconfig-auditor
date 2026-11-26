"""FRRouting configuration normalization and hierarchical parsing."""

from scripts.config_audit.models import ConfigEntry, NormalizedConfig


EVIDENCE_MARKER = "Current configuration:"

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

EXIT_COMMANDS = {
    "exit",
    "exit-address-family",
    "exit-vrf",
    "exit-nexthop-group",
    "exit-link-params",
}


def _extract_evidence(content: str) -> str:
    """Extract the FRR configuration section from collector evidence."""

    lines = content.splitlines()

    for index, line in enumerate(lines):
        if line.strip() == EVIDENCE_MARKER:
            return "\n".join(lines[index + 1:])

    raise ValueError(
        f"Evidence is missing required marker: {EVIDENCE_MARKER}"
    )


def _is_block_header(command: str) -> bool:
    """Identify known FRR configuration context headers."""

    normalized = command.lower()

    return any(
        normalized.startswith(prefix)
        for prefix in BLOCK_PREFIXES
    )


def normalize_frr_config(
    content: str,
    *,
    evidence: bool = False,
    source: str = "",
) -> NormalizedConfig:
    """
    Parse FRR configuration into ordered hierarchical entries.

    Preserves command order and context.
    Ignores formatting delimiters and dynamic FRR version metadata.
    """

    if not isinstance(content, str):
        raise TypeError("Configuration content must be a string.")

    if "\x00" in content:
        raise ValueError("Configuration contains a null byte.")

    content = content.lstrip("\ufeff")

    if evidence:
        content = _extract_evidence(content)

    entries: list[ConfigEntry] = []
    contexts: list[tuple[int, str]] = []

    for line_number, raw_line in enumerate(
        content.splitlines(), start=1
    ):
        expanded = raw_line.expandtabs(4)
        command = expanded.strip()

        if not command:
            continue

        if command == "!":
            contexts.clear()
            continue

        normalized = command.lower()

        if normalized == "end":
            contexts.clear()
            continue

        if normalized in EXIT_COMMANDS:
            if contexts:
                contexts.pop()
            continue

        if normalized.startswith("frr version "):
            continue

        indentation = len(expanded) - len(expanded.lstrip(" "))

        while contexts and indentation <= contexts[-1][0]:
            contexts.pop()

        current_path = tuple(
            header for _, header in contexts
        )

        if _is_block_header(command):
            entries.append(
                ConfigEntry(
                    path=current_path,
                    command=command,
                    kind="block",
                    line_number=line_number,
                )
            )

            contexts.append((indentation, command))
            continue

        entries.append(
            ConfigEntry(
                path=current_path,
                command=command,
                kind="command",
                line_number=line_number,
            )
        )

    return NormalizedConfig(
        entries=tuple(entries),
        source=source,
    )
