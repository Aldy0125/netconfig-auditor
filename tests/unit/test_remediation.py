"""Unit tests for the safe remediation planner."""

import unittest

from scripts.config_audit.models import (
    ConfigEntry,
    NormalizedConfig,
)

from scripts.config_audit.remediation import (
    RemediationPlanStatus,
    build_remediation_plan,
)

from scripts.config_audit.remediation_policy import (
    RemediationOperation,
    RemediationPolicy,
)


class TestRemediationPlanner(unittest.TestCase):

    def setUp(self):
        self.policy = RemediationPolicy(
            allowed_add_commands=frozenset({
                "hostname R1",
                "log stdout",
            }),
            allowed_remove_commands=frozenset({
                "hostname OLD",
                "log file /tmp/frr.log",
                "description uplink",
            }),
        )

    @staticmethod
    def config(*commands, path=()):
        return NormalizedConfig(
            entries=tuple(
                ConfigEntry(
                    path=path,
                    command=command,
                )
                for command in commands
            )
        )

    def test_compliant_configuration_has_no_actions(self):
        desired = self.config("hostname R1")
        actual = self.config("hostname R1")

        plan = build_remediation_plan(
            desired,
            actual,
            self.policy,
        )

        self.assertEqual(
            plan.status,
            RemediationPlanStatus.COMPLIANT,
        )
        self.assertEqual(plan.total_actions, 0)
        self.assertFalse(plan.requires_approval)

    def test_added_actual_command_becomes_remove(self):
        desired = self.config("hostname R1")
        actual = self.config(
            "hostname R1",
            "log file /tmp/frr.log",
        )

        plan = build_remediation_plan(
            desired,
            actual,
            self.policy,
        )

        self.assertEqual(plan.status, RemediationPlanStatus.READY)
        self.assertEqual(plan.total_actions, 1)
        self.assertEqual(
            plan.actions[0].operation,
            RemediationOperation.REMOVE,
        )
        self.assertEqual(
            plan.actions[0].command,
            "log file /tmp/frr.log",
        )

    def test_removed_desired_command_becomes_add(self):
        desired = self.config(
            "hostname R1",
            "log stdout",
        )
        actual = self.config("hostname R1")

        plan = build_remediation_plan(
            desired,
            actual,
            self.policy,
        )

        self.assertEqual(plan.status, RemediationPlanStatus.READY)
        self.assertEqual(plan.total_actions, 1)
        self.assertEqual(
            plan.actions[0].operation,
            RemediationOperation.ADD,
        )
        self.assertEqual(
            plan.actions[0].command,
            "log stdout",
        )

    def test_modified_command_generates_remove_then_add(self):
        desired = self.config("hostname R1")
        actual = self.config("hostname OLD")

        plan = build_remediation_plan(
            desired,
            actual,
            self.policy,
        )

        self.assertEqual(plan.status, RemediationPlanStatus.READY)
        self.assertEqual(plan.total_actions, 2)

        self.assertEqual(
            plan.actions[0].operation,
            RemediationOperation.REMOVE,
        )
        self.assertEqual(
            plan.actions[0].command,
            "hostname OLD",
        )

        self.assertEqual(
            plan.actions[1].operation,
            RemediationOperation.ADD,
        )
        self.assertEqual(
            plan.actions[1].command,
            "hostname R1",
        )

    def test_unknown_command_blocks_plan(self):
        desired = self.config("hostname R1")
        actual = self.config(
            "hostname R1",
            "service password-encryption",
        )

        plan = build_remediation_plan(
            desired,
            actual,
            self.policy,
        )

        self.assertEqual(
            plan.status,
            RemediationPlanStatus.BLOCKED,
        )
        self.assertEqual(plan.blocked_actions, 1)
        self.assertTrue(plan.is_blocked)

    def test_nested_context_blocks_plan(self):
        desired = self.config()
        actual = self.config(
            "description uplink",
            path=("interface eth0",),
        )

        plan = build_remediation_plan(
            desired,
            actual,
            self.policy,
        )

        self.assertEqual(
            plan.status,
            RemediationPlanStatus.BLOCKED,
        )
        self.assertEqual(plan.blocked_actions, 1)

    def test_ready_plan_requires_approval(self):
        desired = self.config("hostname R1")
        actual = self.config("hostname OLD")

        plan = build_remediation_plan(
            desired,
            actual,
            self.policy,
        )

        self.assertTrue(plan.requires_approval)

    def test_approval_can_be_configured(self):
        policy = RemediationPolicy(
            allowed_add_commands=frozenset({"hostname R1"}),
            allowed_remove_commands=frozenset({"hostname OLD"}),
            require_approval=False,
        )

        plan = build_remediation_plan(
            self.config("hostname R1"),
            self.config("hostname OLD"),
            policy,
        )

        self.assertFalse(plan.requires_approval)

    def test_plan_preserves_configuration_hashes(self):
        desired = self.config("hostname R1")
        actual = self.config("hostname OLD")

        plan = build_remediation_plan(
            desired,
            actual,
            self.policy,
        )

        self.assertEqual(len(plan.desired_sha256), 64)
        self.assertEqual(len(plan.actual_sha256), 64)
        self.assertNotEqual(
            plan.desired_sha256,
            plan.actual_sha256,
        )

    def test_invalid_desired_type_is_rejected(self):
        with self.assertRaises(TypeError):
            build_remediation_plan(
                None,
                self.config("hostname R1"),
                self.policy,
            )

    def test_invalid_policy_type_is_rejected(self):
        with self.assertRaises(TypeError):
            build_remediation_plan(
                self.config("hostname R1"),
                self.config("hostname OLD"),
                None,
            )


if __name__ == "__main__":
    unittest.main()
