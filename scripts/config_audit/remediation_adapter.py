"""Device adapter contracts and an in-memory FRR mock."""

import re

from dataclasses import dataclass
from typing import Protocol

from scripts.config_audit.backup import DEFAULT_CONFIG_FILES
from scripts.config_audit.models import ChangeType
from scripts.config_audit.remediation import PlannedAction
from scripts.config_audit.remediation_policy import RemediationOperation


class AdapterError(ValueError):
    """Raised when a device adapter operation is invalid."""


def _validate_device(device):
    if (
        not isinstance(device, str)
        or re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}",
            device,
        ) is None
    ):
        raise AdapterError("Invalid device identity.")

    return device


@dataclass(frozen=True, slots=True)
class DeviceSnapshot:
    """Immutable FRR configuration and runtime snapshot."""

    device: str
    config_files: tuple[tuple[str, bytes], ...]
    running_config: str
    version: str

    def __post_init__(self):
        _validate_device(self.device)

        if not isinstance(self.config_files, tuple):
            raise TypeError("config_files must be a tuple.")

        names = []

        for entry in self.config_files:
            if not isinstance(entry, tuple) or len(entry) != 2:
                raise AdapterError("Invalid configuration file entry.")

            name, content = entry

            if (
                not isinstance(name, str)
                or name in {"", ".", ".."}
                or "/" in name
                or "\\" in name
            ):
                raise AdapterError("Invalid configuration filename.")

            if not isinstance(content, bytes):
                raise TypeError("Configuration content must be bytes.")

            names.append(name)

        if len(names) != len(set(names)):
            raise AdapterError("Duplicate configuration filenames.")

        if set(names) != set(DEFAULT_CONFIG_FILES):
            raise AdapterError(
                "Snapshot must contain all required FRR configuration files."
            )

        if (
            not isinstance(self.running_config, str)
            or not self.running_config.strip()
        ):
            raise AdapterError("Running configuration is required.")

        if (
            not isinstance(self.version, str)
            or not self.version.strip()
        ):
            raise AdapterError("FRR version is required.")


class DeviceAdapter(Protocol):
    """Contract implemented by mock and live network adapters."""

    def get_device_identity(self) -> str:
        ...

    def capture_snapshot(self) -> DeviceSnapshot:
        ...

    def get_running_config(self) -> str:
        ...

    def apply_action(self, action: PlannedAction) -> None:
        ...

    def restore_snapshot(self, snapshot: DeviceSnapshot) -> None:
        ...


class MockFRRAdapter:
    """In-memory FRR device simulator.

    This adapter does not execute shell commands, SSH, or router commands.
    ADD and REMOVE operate on exact global configuration lines only.
    """

    def __init__(
        self,
        device,
        running_config,
        *,
        version="FRRouting 10.7.1",
        fail_on_action_number=None,
        fail_capture=False,
        fail_restore=False,
    ):
        self._device = _validate_device(device)

        if (
            not isinstance(running_config, str)
            or not running_config.strip()
        ):
            raise AdapterError("Running configuration is required.")

        if not isinstance(version, str) or not version.strip():
            raise AdapterError("FRR version is required.")

        if (
            fail_on_action_number is not None
            and (
                not isinstance(fail_on_action_number, int)
                or isinstance(fail_on_action_number, bool)
                or fail_on_action_number < 1
            )
        ):
            raise ValueError("Invalid failure injection index.")

        for name, value in (
            ("fail_capture", fail_capture),
            ("fail_restore", fail_restore),
        ):
            if not isinstance(value, bool):
                raise TypeError(f"{name} must be a boolean.")

        self._version = version
        self._commands = self._extract_commands(running_config)
        self._pending_replacement_index = None

        self.fail_on_action_number = fail_on_action_number
        self.fail_capture = fail_capture
        self.fail_restore = fail_restore

        self._action_count = 0
        self._executed_actions = []

    @staticmethod
    def _extract_commands(running_config):
        commands = []

        for line in running_config.splitlines():
            stripped = line.strip()

            if (
                not stripped
                or stripped == "Current configuration:"
                or stripped == "!"
                or stripped == "end"
                or stripped.startswith("frr version ")
            ):
                continue

            if line != line.lstrip():
                raise AdapterError(
                    "Mock adapter supports global configuration only."
                )

            commands.append(stripped)

        return commands

    def get_device_identity(self) -> str:
        return self._device

    def get_running_config(self) -> str:
        version_number = self._version.rsplit(" ", 1)[-1]

        lines = [
            "Current configuration:",
            f"frr version {version_number}",
            *self._commands,
            "end",
        ]

        return "\n".join(lines) + "\n"

    def capture_snapshot(self) -> DeviceSnapshot:
        if self.fail_capture:
            raise AdapterError("Mock snapshot capture failed.")

        config_files = (
            ("daemons", b"zebra=yes\n"),
            (
                "frr.conf",
                ("\n".join(self._commands) + "\n").encode("utf-8"),
            ),
            (
                "vtysh.conf",
                b"service integrated-vtysh-config\n",
            ),
        )

        return DeviceSnapshot(
            device=self._device,
            config_files=config_files,
            running_config=self.get_running_config(),
            version=self._version,
        )

    def apply_action(self, action: PlannedAction) -> None:
        if not isinstance(action, PlannedAction):
            raise TypeError("action must be a PlannedAction.")

        if not action.policy_decision.allowed:
            raise AdapterError("Blocked action cannot be executed.")

        if action.path != ():
            raise AdapterError(
                "Mock adapter supports global configuration only."
            )

        if (
            not isinstance(action.command, str)
            or not action.command
            or action.command != action.command.strip()
            or "\n" in action.command
            or "\r" in action.command
        ):
            raise AdapterError("Invalid action command.")

        if self._pending_replacement_index is not None:
            if not (
                action.operation == RemediationOperation.ADD
                and action.change_type == ChangeType.MODIFIED
            ):
                raise AdapterError(
                    "Modified replacement must be completed immediately."
                )

        self._action_count += 1

        if self.fail_on_action_number == self._action_count:
            raise AdapterError("Injected mock execution failure.")

        if action.operation == RemediationOperation.ADD:
            if action.command in self._commands:
                raise AdapterError("Command already exists.")

            if action.change_type == ChangeType.MODIFIED:
                if self._pending_replacement_index is None:
                    raise AdapterError(
                        "Modified ADD has no preceding REMOVE."
                    )

                index = min(
                    self._pending_replacement_index,
                    len(self._commands),
                )

                self._commands.insert(index, action.command)
                self._pending_replacement_index = None

            else:
                self._commands.append(action.command)

        elif action.operation == RemediationOperation.REMOVE:
            if action.command not in self._commands:
                raise AdapterError("Command does not exist.")

            index = self._commands.index(action.command)
            self._commands.pop(index)

            if action.change_type == ChangeType.MODIFIED:
                if self._pending_replacement_index is not None:
                    raise AdapterError(
                        "Another modified replacement is pending."
                    )

                self._pending_replacement_index = index

        else:
            raise AdapterError("Unsupported remediation operation.")

        self._executed_actions.append(action)

    def restore_snapshot(self, snapshot: DeviceSnapshot) -> None:
        if not isinstance(snapshot, DeviceSnapshot):
            raise TypeError("snapshot must be a DeviceSnapshot.")

        if snapshot.device != self._device:
            raise AdapterError("Snapshot device mismatch.")

        if self.fail_restore:
            raise AdapterError("Injected mock restoration failure.")

        self._commands = self._extract_commands(
            snapshot.running_config
        )
        self._pending_replacement_index = None
        self._version = snapshot.version

    @property
    def executed_actions(self):
        return tuple(self._executed_actions)
