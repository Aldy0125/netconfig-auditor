"""Unit tests for device adapter and Mock FRR."""

import unittest

from scripts.config_audit.models import ChangeType

from scripts.config_audit.remediation import PlannedAction

from scripts.config_audit.remediation_policy import (
    PolicyDecision,
    PolicyStatus,
    RemediationOperation,
)

from scripts.config_audit.remediation_adapter import (
    AdapterError,
    DeviceSnapshot,
    MockFRRAdapter,
)


INITIAL_CONFIG = (
    "Current configuration:\n"
    "frr version 10.7.1\n"
    "hostname OLD\n"
    "log stdout\n"
    "end\n"
)


def make_action(
    operation,
    command,
    *,
    allowed=True,
    path=(),
    change_type=ChangeType.ADDED,
):
    status = (
        PolicyStatus.ALLOWED
        if allowed
        else PolicyStatus.BLOCKED
    )

    return PlannedAction(
        operation=operation,
        path=path,
        command=command,
        change_type=change_type,
        policy_decision=PolicyDecision(
            status=status,
            reason="Unit test decision.",
        ),
    )


class TestMockFRRAdapter(unittest.TestCase):

    def setUp(self):
        self.adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
        )

    # 1. Device identity

    def test_device_identity_is_returned(self):
        self.assertEqual(
            self.adapter.get_device_identity(),
            "R1",
        )

    # 2. Snapshot capture

    def test_snapshot_contains_required_configuration_files(self):
        snapshot = self.adapter.capture_snapshot()

        self.assertIsInstance(snapshot, DeviceSnapshot)

        self.assertEqual(
            {name for name, _ in snapshot.config_files},
            {"daemons", "frr.conf", "vtysh.conf"},
        )

    # 3. Snapshot contains runtime evidence

    def test_snapshot_contains_running_configuration_and_version(self):
        snapshot = self.adapter.capture_snapshot()

        self.assertIn(
            "Current configuration:",
            snapshot.running_config,
        )
        self.assertIn("FRRouting", snapshot.version)

    # 4. ADD action

    def test_add_action_updates_running_configuration(self):
        action = make_action(
            RemediationOperation.ADD,
            "hostname R1",
        )

        self.adapter.apply_action(action)

        self.assertIn(
            "hostname R1",
            self.adapter.get_running_config(),
        )

        self.assertEqual(
            len(self.adapter.executed_actions),
            1,
        )

    # 5. REMOVE action

    def test_remove_action_updates_running_configuration(self):
        action = make_action(
            RemediationOperation.REMOVE,
            "hostname OLD",
        )

        self.adapter.apply_action(action)

        self.assertNotIn(
            "hostname OLD",
            self.adapter.get_running_config(),
        )

    # 6. Duplicate ADD rejected

    def test_duplicate_add_action_is_rejected(self):
        action = make_action(
            RemediationOperation.ADD,
            "hostname OLD",
        )

        with self.assertRaisesRegex(
            AdapterError,
            "already exists",
        ):
            self.adapter.apply_action(action)

    # 7. Missing REMOVE rejected

    def test_remove_missing_command_is_rejected(self):
        action = make_action(
            RemediationOperation.REMOVE,
            "hostname UNKNOWN",
        )

        with self.assertRaisesRegex(
            AdapterError,
            "does not exist",
        ):
            self.adapter.apply_action(action)

    # 8. Blocked action rejected

    def test_blocked_action_is_rejected(self):
        action = make_action(
            RemediationOperation.ADD,
            "hostname R1",
            allowed=False,
        )

        with self.assertRaisesRegex(
            AdapterError,
            "Blocked action",
        ):
            self.adapter.apply_action(action)

    # 9. Nested context rejected

    def test_nested_context_is_rejected(self):
        action = make_action(
            RemediationOperation.ADD,
            "description uplink",
            path=("interface eth0",),
        )

        with self.assertRaisesRegex(
            AdapterError,
            "global configuration",
        ):
            self.adapter.apply_action(action)

    # 10. Invalid action type

    def test_invalid_action_type_is_rejected(self):
        with self.assertRaises(TypeError):
            self.adapter.apply_action("hostname R1")

    # 11. Snapshot restoration

    def test_restore_snapshot_restores_previous_state(self):
        snapshot = self.adapter.capture_snapshot()

        self.adapter.apply_action(
            make_action(
                RemediationOperation.REMOVE,
                "hostname OLD",
            )
        )

        self.adapter.restore_snapshot(snapshot)

        self.assertIn(
            "hostname OLD",
            self.adapter.get_running_config(),
        )

    # 12. Wrong device snapshot rejected

    def test_wrong_device_snapshot_is_rejected(self):
        snapshot = DeviceSnapshot(
            device="R2",
            config_files=(
                ("daemons", b"zebra=yes\n"),
                ("frr.conf", b"hostname R2\n"),
                ("vtysh.conf", b"service integrated-vtysh-config\n"),
            ),
            running_config=INITIAL_CONFIG,
            version="FRRouting 10.7.1",
        )

        with self.assertRaisesRegex(
            AdapterError,
            "device mismatch",
        ):
            self.adapter.restore_snapshot(snapshot)

    # 13. Invalid device rejected

    def test_invalid_device_is_rejected(self):
        with self.assertRaises(AdapterError):
            MockFRRAdapter(
                "../R1",
                INITIAL_CONFIG,
            )

    # 14. Missing backup configuration file rejected

    def test_snapshot_missing_required_file_is_rejected(self):
        with self.assertRaisesRegex(
            AdapterError,
            "required FRR configuration files",
        ):
            DeviceSnapshot(
                device="R1",
                config_files=(
                    ("frr.conf", b"hostname R1\n"),
                ),
                running_config=INITIAL_CONFIG,
                version="FRRouting 10.7.1",
            )

    # 15. Invalid configuration file content rejected

    def test_snapshot_invalid_file_content_is_rejected(self):
        with self.assertRaises(TypeError):
            DeviceSnapshot(
                device="R1",
                config_files=(
                    ("daemons", "zebra=yes"),
                    ("frr.conf", b"hostname R1\n"),
                    ("vtysh.conf", b"service integrated-vtysh-config\n"),
                ),
                running_config=INITIAL_CONFIG,
                version="FRRouting 10.7.1",
            )

    # 16. Duplicate snapshot filenames rejected

    def test_snapshot_duplicate_filenames_are_rejected(self):
        with self.assertRaisesRegex(
            AdapterError,
            "Duplicate configuration filenames",
        ):
            DeviceSnapshot(
                device="R1",
                config_files=(
                    ("daemons", b"zebra=yes\n"),
                    ("daemons", b"zebra=no\n"),
                    ("frr.conf", b"hostname R1\n"),
                    ("vtysh.conf", b"service integrated-vtysh-config\n"),
                ),
                running_config=INITIAL_CONFIG,
                version="FRRouting 10.7.1",
            )

    # 17. Injected execution failure

    def test_injected_execution_failure(self):
        adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_on_action_number=1,
        )

        with self.assertRaisesRegex(
            AdapterError,
            "execution failure",
        ):
            adapter.apply_action(
                make_action(
                    RemediationOperation.ADD,
                    "hostname R1",
                )
            )

        self.assertNotIn(
            "hostname R1",
            adapter.get_running_config(),
        )

    # 18. Snapshot capture failure

    def test_injected_snapshot_failure(self):
        adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_capture=True,
        )

        with self.assertRaisesRegex(
            AdapterError,
            "snapshot capture failed",
        ):
            adapter.capture_snapshot()

    # 19. Restoration failure

    def test_injected_restoration_failure(self):
        adapter = MockFRRAdapter(
            "R1",
            INITIAL_CONFIG,
            fail_restore=True,
        )

        snapshot = adapter.capture_snapshot()

        with self.assertRaisesRegex(
            AdapterError,
            "restoration failure",
        ):
            adapter.restore_snapshot(snapshot)

    # 20. Unsupported nested input configuration

    def test_initial_nested_configuration_is_rejected(self):
        with self.assertRaisesRegex(
            AdapterError,
            "global configuration only",
        ):
            MockFRRAdapter(
                "R1",
                "Current configuration:\n"
                "interface eth0\n"
                " description uplink\n",
            )


    def test_modified_command_replacement_preserves_position(self):
        self.adapter.apply_action(
            make_action(
                RemediationOperation.REMOVE,
                "hostname OLD",
                change_type=ChangeType.MODIFIED,
            )
        )

        self.adapter.apply_action(
            make_action(
                RemediationOperation.ADD,
                "hostname R1",
                change_type=ChangeType.MODIFIED,
            )
        )

        commands = self.adapter.get_running_config().splitlines()

        self.assertLess(
            commands.index("hostname R1"),
            commands.index("log stdout"),
        )

        self.assertNotIn("hostname OLD", commands)


if __name__ == "__main__":
    unittest.main()
