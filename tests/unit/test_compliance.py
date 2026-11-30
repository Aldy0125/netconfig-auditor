"""Unit tests for configuration compliance scoring."""

import unittest

from scripts.config_audit.compliance import evaluate_compliance
from scripts.config_audit.models import AuditStatus
from scripts.config_audit.normalizer import normalize_frr_config


class TestComplianceEngine(unittest.TestCase):

    def test_identical_configurations_score_100(self):
        desired = normalize_frr_config(
            "hostname R1\nlog stdout\n"
        )
        actual = normalize_frr_config(
            "hostname R1\nlog stdout\n"
        )

        report = evaluate_compliance(desired, actual)

        self.assertEqual(report.score, 100.0)
        self.assertEqual(report.status, AuditStatus.COMPLIANT)
        self.assertTrue(report.is_compliant)

    def test_one_removed_command_scores_80(self):
        desired = normalize_frr_config(
            "hostname R1\n"
            "log stdout\n"
            "service integrated-vtysh-config\n"
            "ip forwarding\n"
            "ipv6 forwarding\n"
        )
        actual = normalize_frr_config(
            "hostname R1\n"
            "log stdout\n"
            "service integrated-vtysh-config\n"
            "ip forwarding\n"
        )

        report = evaluate_compliance(desired, actual)

        self.assertEqual(report.score, 80.0)
        self.assertEqual(report.removed, 1)
        self.assertEqual(report.exact_matches, 4)

    def test_one_added_command_scores_83_33(self):
        desired = normalize_frr_config(
            "hostname R1\n"
            "log stdout\n"
            "service integrated-vtysh-config\n"
            "ip forwarding\n"
            "ipv6 forwarding\n"
        )
        actual = normalize_frr_config(
            "hostname R1\n"
            "log stdout\n"
            "service integrated-vtysh-config\n"
            "ip forwarding\n"
            "ipv6 forwarding\n"
            "ip multicast-routing\n"
        )

        report = evaluate_compliance(desired, actual)

        self.assertEqual(report.score, 83.33)
        self.assertEqual(report.added, 1)
        self.assertEqual(report.exact_matches, 5)

    def test_one_modified_command_scores_80(self):
        desired = normalize_frr_config(
            "hostname R1\n"
            "log stdout\n"
            "service integrated-vtysh-config\n"
            "ip forwarding\n"
            "ipv6 forwarding\n"
        )
        actual = normalize_frr_config(
            "hostname R1\n"
            "log stdout\n"
            "service integrated-vtysh-config\n"
            "ip forwarding\n"
            "no ipv6 forwarding\n"
        )

        report = evaluate_compliance(desired, actual)

        self.assertEqual(report.score, 80.0)
        self.assertEqual(report.modified, 1)
        self.assertEqual(report.exact_matches, 4)

    def test_empty_actual_configuration_scores_zero(self):
        desired = normalize_frr_config("hostname R1\n")
        actual = normalize_frr_config("")

        report = evaluate_compliance(desired, actual)

        self.assertEqual(report.score, 0.0)
        self.assertEqual(report.removed, 1)

    def test_empty_desired_configuration_scores_zero(self):
        desired = normalize_frr_config("")
        actual = normalize_frr_config("hostname R1\n")

        report = evaluate_compliance(desired, actual)

        self.assertEqual(report.score, 0.0)
        self.assertEqual(report.added, 1)

    def test_two_empty_configurations_are_rejected(self):
        desired = normalize_frr_config("")
        actual = normalize_frr_config("")

        with self.assertRaises(ValueError):
            evaluate_compliance(desired, actual)

    def test_compliance_score_stays_within_valid_range(self):
        desired = normalize_frr_config(
            "hostname R1\nlog stdout\n"
        )
        actual = normalize_frr_config(
            "hostname R2\nlog file /tmp/frr.log\n"
        )

        report = evaluate_compliance(desired, actual)

        self.assertGreaterEqual(report.score, 0.0)
        self.assertLessEqual(report.score, 100.0)


if __name__ == "__main__":
    unittest.main()
