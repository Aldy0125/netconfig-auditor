"""Unit tests for the structured FRR configuration diff engine."""

import unittest

from scripts.config_audit.diff_engine import diff_configs
from scripts.config_audit.models import ChangeType
from scripts.config_audit.normalizer import normalize_frr_config


class TestConfigDiffEngine(unittest.TestCase):

    def test_identical_configurations_have_no_changes(self):
        desired = normalize_frr_config("hostname R1\n")
        actual = normalize_frr_config("hostname R1\n")

        self.assertEqual(diff_configs(desired, actual), ())

    def test_added_command_is_detected(self):
        desired = normalize_frr_config("interface lo\n")
        actual = normalize_frr_config(
            "interface lo\n description uplink\n"
        )

        changes = diff_configs(desired, actual)

        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0].change_type, ChangeType.ADDED)
        self.assertEqual(changes[0].command, "description uplink")
        self.assertEqual(changes[0].path, ("interface lo",))

    def test_removed_command_is_detected(self):
        desired = normalize_frr_config(
            "interface lo\n description uplink\n"
        )
        actual = normalize_frr_config("interface lo\n")

        changes = diff_configs(desired, actual)

        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0].change_type, ChangeType.REMOVED)
        self.assertEqual(changes[0].command, "description uplink")

    def test_single_command_replacement_is_modified(self):
        desired = normalize_frr_config(
            "interface lo\n description old\n"
        )
        actual = normalize_frr_config(
            "interface lo\n description new\n"
        )

        changes = diff_configs(desired, actual)

        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0].change_type, ChangeType.MODIFIED)
        self.assertEqual(changes[0].previous_command, "description old")
        self.assertEqual(changes[0].command, "description new")

    def test_ambiguous_replacements_remain_added_and_removed(self):
        desired = normalize_frr_config(
            "interface lo\n"
            " description old\n"
            " ip address 10.0.0.1/24\n"
        )
        actual = normalize_frr_config(
            "interface lo\n"
            " description new\n"
            " ip address 10.0.0.2/24\n"
        )

        changes = diff_configs(desired, actual)

        types = [change.change_type for change in changes]

        self.assertEqual(types.count(ChangeType.ADDED), 2)
        self.assertEqual(types.count(ChangeType.REMOVED), 2)
        self.assertNotIn(ChangeType.MODIFIED, types)

    def test_different_hierarchical_contexts_are_not_paired(self):
        desired = normalize_frr_config(
            "interface lo\n description old\n"
        )
        actual = normalize_frr_config(
            "interface eth0\n description new\n"
        )

        changes = diff_configs(desired, actual)

        types = [change.change_type for change in changes]

        self.assertIn(ChangeType.ADDED, types)
        self.assertIn(ChangeType.REMOVED, types)
        self.assertIn(ChangeType.MODIFIED, types)

    def test_reordered_commands_are_detected(self):
        desired = normalize_frr_config(
            "interface lo\n"
            " description uplink\n"
            " shutdown\n"
        )
        actual = normalize_frr_config(
            "interface lo\n"
            " shutdown\n"
            " description uplink\n"
        )

        changes = diff_configs(desired, actual)

        types = [change.change_type for change in changes]

        self.assertIn(ChangeType.ADDED, types)
        self.assertIn(ChangeType.REMOVED, types)
        self.assertNotIn(ChangeType.MODIFIED, types)

    def test_modified_change_preserves_actual_line_number(self):
        desired = normalize_frr_config(
            "interface lo\n description old\n"
        )
        actual = normalize_frr_config(
            "\ninterface lo\n description new\n"
        )

        changes = diff_configs(desired, actual)

        modified = next(
            change
            for change in changes
            if change.change_type == ChangeType.MODIFIED
        )

        self.assertEqual(modified.line_number, 3)
        self.assertEqual(modified.previous_command, "description old")


if __name__ == "__main__":
    unittest.main()
