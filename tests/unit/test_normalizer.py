"""Unit tests for FRR configuration normalization."""

import unittest

from scripts.config_audit.normalizer import normalize_frr_config


class TestFRRNormalizer(unittest.TestCase):

    def test_evidence_metadata_is_ignored(self):
        desired = """
frr defaults traditional
hostname R1
domainname localdomain
log stdout
service integrated-vtysh-config
"""

        evidence = """
NetConfig Auditor - Running Configuration Evidence
Run ID: TEST-001
Device: R1
Command: show running-config
Exit Code: 0

Building configuration...

Current configuration:
!
frr version 10.7.1_git
frr defaults traditional
hostname R1
domainname localdomain
log stdout
service integrated-vtysh-config
!
end
"""

        expected = normalize_frr_config(desired)
        actual = normalize_frr_config(evidence, evidence=True)

        self.assertEqual(
            expected.canonical_lines,
            actual.canonical_lines,
        )

    def test_interface_hierarchy_is_preserved(self):
        content = """
interface lo
 description NCA-DRIFT-TEST
exit
"""

        result = normalize_frr_config(content)

        self.assertEqual(len(result.entries), 2)

        block, command = result.entries

        self.assertEqual(block.kind, "block")
        self.assertEqual(block.command, "interface lo")

        self.assertEqual(command.kind, "command")
        self.assertEqual(command.path, ("interface lo",))
        self.assertEqual(
            command.command,
            "description NCA-DRIFT-TEST",
        )

    def test_nested_address_family_context(self):
        content = """
router bgp 65000
 address-family ipv4 unicast
  network 10.0.0.0/24
 exit-address-family
exit
"""

        result = normalize_frr_config(content)

        network_entry = next(
            entry
            for entry in result.entries
            if entry.command == "network 10.0.0.0/24"
        )

        self.assertEqual(
            network_entry.path,
            (
                "router bgp 65000",
                "address-family ipv4 unicast",
            ),
        )

    def test_missing_evidence_marker_is_rejected(self):
        with self.assertRaises(ValueError):
            normalize_frr_config(
                "hostname R1",
                evidence=True,
            )

    def test_null_byte_is_rejected(self):
        with self.assertRaises(ValueError):
            normalize_frr_config("hostname R1\x00")

    def test_command_order_is_preserved(self):
        first = normalize_frr_config(
            "hostname R1\nlog stdout\n"
        )

        second = normalize_frr_config(
            "log stdout\nhostname R1\n"
        )

        self.assertNotEqual(
            first.canonical_lines,
            second.canonical_lines,
        )


if __name__ == "__main__":
    unittest.main()
