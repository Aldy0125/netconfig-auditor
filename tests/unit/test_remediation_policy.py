"""Unit tests for remediation security policy."""

import unittest

from scripts.config_audit.remediation_policy import (
    PolicyStatus,
    RemediationOperation,
    RemediationPolicy,
)

class TestRemediationPolicy(unittest.TestCase):

    def setUp(self):
        self.policy = RemediationPolicy(
            allowed_add_commands=frozenset({
                "hostname R1",
                "log stdout",
            }),
            allowed_remove_commands=frozenset({
                "hostname OLD",
                "log file /tmp/frr.log",
            }),
        )

    def test_allowed_add_command(self):
        result = self.policy.evaluate(
            RemediationOperation.ADD,
            (),
            "hostname R1",
        )
        self.assertEqual(result.status, PolicyStatus.ALLOWED)

    def test_allowed_remove_command(self):
        result = self.policy.evaluate(
            RemediationOperation.REMOVE,
            (),
            "hostname OLD",
        )
        self.assertTrue(result.allowed)

    def test_unknown_command_is_blocked(self):
        result = self.policy.evaluate(
            RemediationOperation.ADD,
            (),
            "log file /var/log/frr.log",
        )
        self.assertEqual(result.status, PolicyStatus.BLOCKED)

    def test_sensitive_commands_are_rejected(self):
        commands = (
            "username admin password supersecret",
            "snmp-server community private RO",
            "ip ospf authentication-key supersecret",
            "tacacs-server key 7 encryptedvalue",
            "snmp-server user monitor group NMS v3 auth sha SECRET",
        )

        for command in commands:
            with self.subTest(command=command):
                result = self.policy.evaluate(
                    RemediationOperation.ADD,
                    (),
                    command,
                )
                self.assertEqual(result.status, PolicyStatus.BLOCKED)

    def test_sensitive_command_cannot_enter_allowlist(self):
        with self.assertRaisesRegex(
            ValueError,
            "Credential-bearing command",
        ):
            RemediationPolicy(
                allowed_add_commands=frozenset({
                    "username admin password supersecret",
                }),
                allowed_remove_commands=frozenset(),
            )

    def test_unapproved_path_is_blocked(self):
        result = self.policy.evaluate(
            RemediationOperation.ADD,
            ("interface eth0",),
            "hostname R1",
        )
        self.assertEqual(result.status, PolicyStatus.BLOCKED)

    def test_shell_metacharacters_are_rejected(self):
        for command in (
            "hostname R1; reload",
            "hostname R1 && reload",
            "hostname $(whoami)",
            "hostname R1 | reload",
            "hostname `whoami`",
        ):
            with self.subTest(command=command):
                with self.assertRaises(ValueError):
                    self.policy.evaluate(
                        RemediationOperation.ADD,
                        (),
                        command,
                    )

    def test_multiline_command_is_rejected(self):
        with self.assertRaises(ValueError):
            self.policy.evaluate(
                RemediationOperation.ADD,
                (),
                "hostname R1\nreload",
            )

    def test_control_command_is_rejected(self):
        with self.assertRaises(ValueError):
            self.policy.evaluate(
                RemediationOperation.REMOVE,
                (),
                "write memory",
            )

    def test_block_level_command_is_rejected(self):
        with self.assertRaises(ValueError):
            self.policy.evaluate(
                RemediationOperation.ADD,
                (),
                "interface eth0",
            )

    def test_invalid_operation_type_is_rejected(self):
        with self.assertRaises(TypeError):
            self.policy.evaluate(
                "add",
                (),
                "hostname R1",
            )

    def test_invalid_path_type_is_rejected(self):
        with self.assertRaises(TypeError):
            self.policy.evaluate(
                RemediationOperation.ADD,
                ["interface eth0"],
                "hostname R1",
            )

    def test_empty_command_is_rejected(self):
        with self.assertRaises(ValueError):
            self.policy.evaluate(
                RemediationOperation.ADD,
                (),
                "",
            )

    def test_mutable_allowlist_is_rejected(self):
        with self.assertRaises(TypeError):
            RemediationPolicy(
                allowed_add_commands={"hostname R1"},
                allowed_remove_commands=frozenset(),
            )

    def test_invalid_approval_type_is_rejected(self):
        with self.assertRaises(TypeError):
            RemediationPolicy(
                allowed_add_commands=frozenset(),
                allowed_remove_commands=frozenset(),
                require_approval="yes",
            )

if __name__ == "__main__":
    unittest.main()
