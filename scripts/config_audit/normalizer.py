"""FRRouting configuration normalization and hierarchical parsing."""

from collections import Counter
import re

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


def _normalize_ospf_passive(entries: list[ConfigEntry]) -> tuple[ConfigEntry, ...]:
    """Place a single unqualified passive flag at the end of its interface.

    FRR 10.7 emits the interface form for the lab's router-level commands.
    Leave ambiguous scopes, defaults, overrides and duplicates untouched.
    """
    blocks = Counter(e.command for e in entries if not e.path and e.kind == "block")
    if blocks["router ospf"] != 1 or any(
        name.startswith("router ospf ") for name in blocks
    ):
        return tuple(entries)

    flags: dict[str, list[int]] = {}
    ends: dict[str, int] = {}
    for index, entry in enumerate(entries):
        if not entry.path:
            if entry.kind == "block" and entry.command.startswith("interface "):
                ends[entry.command] = index
            continue

        block = entry.path[0]
        if block.startswith("interface "):
            ends[block] = index
        if len(entry.path) != 1:
            continue

        command = entry.command
        if block == "router ospf":
            if not re.match(r"^(?:no )?passive-interface\b", command):
                continue
            match = re.fullmatch(r"passive-interface (\S+)", command)
            if not match or match[1] == "default":
                return tuple(entries)
            block = f"interface {match[1]}"
        elif block.startswith("interface ") and re.match(
            r"^(?:no )?ip ospf passive\b", command
        ):
            if command != "ip ospf passive":
                return tuple(entries)
        else:
            continue
        flags.setdefault(block, []).append(index)

    # Move only the passive statement. Preserve all other command ordering
    # and keep the original line number for diagnostics.
    moved = set()
    insert_after = {}
    for block, indices in flags.items():
        if len(indices) != 1 or blocks[block] != 1 or not re.fullmatch(
            r"interface \S+", block
        ):
            continue
        index = indices[0]
        moved.add(index)
        insert_after[ends[block]] = ConfigEntry(
            path=(block,), command="ip ospf passive",
            line_number=entries[index].line_number,
        )

    result = []
    for index, entry in enumerate(entries):
        if index not in moved:
            result.append(entry)
        if index in insert_after:
            result.append(insert_after[index])
    return tuple(result)


def normalize_frr_config(
    content: str,
    *,
    evidence: bool = False,
    source: str = "",
) -> NormalizedConfig:
    """
    Parse FRR configuration into ordered hierarchical entries.

    Preserves command order and context except for unambiguous OSPF
    passive-interface aliases in a single default routing instance.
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
        entries=_normalize_ospf_passive(entries),
        source=source,
    )
