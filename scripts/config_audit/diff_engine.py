"""Ordered structured diff engine for normalized FRR configurations."""

from collections import defaultdict
from difflib import SequenceMatcher

from scripts.config_audit.models import (
    ChangeType,
    ConfigChange,
    ConfigEntry,
    NormalizedConfig,
)


def _added(entry: ConfigEntry) -> ConfigChange:
    return ConfigChange(
        change_type=ChangeType.ADDED,
        path=entry.path,
        command=entry.command,
        line_number=entry.line_number,
    )


def _removed(entry: ConfigEntry) -> ConfigChange:
    return ConfigChange(
        change_type=ChangeType.REMOVED,
        path=entry.path,
        command=entry.command,
        line_number=entry.line_number,
    )


def _replace_changes(
    desired_entries: tuple[ConfigEntry, ...],
    actual_entries: tuple[ConfigEntry, ...],
) -> list[ConfigChange]:
    """
    Classify replacement entries conservatively.

    A replacement is MODIFIED only when exactly one desired
    and one actual entry share the same hierarchy path and kind.

    Ambiguous replacements remain ADDED and REMOVED.
    """

    desired_groups = defaultdict(list)
    actual_groups = defaultdict(list)

    for index, entry in enumerate(desired_entries):
        desired_groups[(entry.path, entry.kind)].append(
            (index, entry)
        )

    for index, entry in enumerate(actual_entries):
        actual_groups[(entry.path, entry.kind)].append(
            (index, entry)
        )

    paired_desired = set()
    modified_actual = {}

    for context, actual_group in actual_groups.items():
        desired_group = desired_groups.get(context, [])

        if len(actual_group) == 1 and len(desired_group) == 1:
            actual_index, actual_entry = actual_group[0]
            desired_index, desired_entry = desired_group[0]

            paired_desired.add(desired_index)

            modified_actual[actual_index] = ConfigChange(
                change_type=ChangeType.MODIFIED,
                path=actual_entry.path,
                command=actual_entry.command,
                line_number=actual_entry.line_number,
                previous_command=desired_entry.command,
            )

    changes = []

    for index, entry in enumerate(actual_entries):
        if index in modified_actual:
            changes.append(modified_actual[index])
        else:
            changes.append(_added(entry))

    for index, entry in enumerate(desired_entries):
        if index not in paired_desired:
            changes.append(_removed(entry))

    return changes


def diff_configs(
    desired: NormalizedConfig,
    actual: NormalizedConfig,
) -> tuple[ConfigChange, ...]:
    """
    Compare desired and actual normalized configurations.

    Preserves configuration order and hierarchical context.
    Uses conservative replacement classification.

    Note:
        This is an ordered structural comparison, not a complete
        FRRouting semantic-equivalence engine.
    """

    if not isinstance(desired, NormalizedConfig):
        raise TypeError("desired must be a NormalizedConfig.")

    if not isinstance(actual, NormalizedConfig):
        raise TypeError("actual must be a NormalizedConfig.")

    desired_keys = [
        entry.canonical_value()
        for entry in desired.entries
    ]

    actual_keys = [
        entry.canonical_value()
        for entry in actual.entries
    ]

    matcher = SequenceMatcher(
        a=desired_keys,
        b=actual_keys,
        autojunk=False,
    )

    changes = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():

        if tag == "equal":
            continue

        if tag == "delete":
            for entry in desired.entries[i1:i2]:
                changes.append(_removed(entry))

        elif tag == "insert":
            for entry in actual.entries[j1:j2]:
                changes.append(_added(entry))

        elif tag == "replace":
            changes.extend(
                _replace_changes(
                    desired.entries[i1:i2],
                    actual.entries[j1:j2],
                )
            )

    return tuple(changes)
