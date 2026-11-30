"""Unit tests for configuration drift detection."""

import unittest

from scripts.config_audit.drift_detector import analyze_drift
from scripts.config_audit.models import AuditStatus
from scripts.config_audit.normalizer import normalize_frr_config


class TestDriftDetector(unittest.TestCase):

    def test_identical_configuration_is_compliant(self):
        desired = normalize_frr_config("hostname R1\n")
        actual = normalize_frr_config("hostname R1\n")

        report = analyze_drift(desired, actual)

        self.assertEqual(report.status, AuditStatus.COMPLIANT)
        self.assertTrue(report.is_compliant)
        self.assertEqual(report.total_changes, 0)

    def test_different_configuration_is_drift(self):
        desired = normalize_frr_config("hostname R1\n")
        actual = normalize_frr_config("hostname R2\n")

        report = analyze_drift(desired, actual)

        self.assertEqual(report.status, AuditStatus.DRIFT)
        self.assertFalse(report.is_compliant)
        self.assertGreater(report.total_changes, 0)

    def test_report_contains_both_hashes(self):
        desired = normalize_frr_config("hostname R1\n")
        actual = normalize_frr_config("hostname R2\n")

        report = analyze_drift(desired, actual)

        self.assertEqual(len(report.desired_sha256), 64)
        self.assertEqual(len(report.actual_sha256), 64)
        self.assertNotEqual(
            report.desired_sha256,
            report.actual_sha256,
        )

    def test_compliant_report_has_equal_hashes(self):
        desired = normalize_frr_config("hostname R1\n")
        actual = normalize_frr_config("hostname R1\n")

        report = analyze_drift(desired, actual)

        self.assertEqual(
            report.desired_sha256,
            report.actual_sha256,
        )

    def test_change_counts_are_correct(self):
        desired = normalize_frr_config(
            "interface lo\n description old\n"
        )
        actual = normalize_frr_config(
            "interface lo\n description new\n"
        )

        report = analyze_drift(desired, actual)
        counts = report.change_counts

        self.assertEqual(report.total_changes, 1)
        self.assertEqual(counts["modified"], 1)
        self.assertEqual(counts["added"], 0)
        self.assertEqual(counts["removed"], 0)

    def test_all_change_categories_are_present(self):
        desired = normalize_frr_config("hostname R1\n")
        actual = normalize_frr_config("hostname R2\n")

        report = analyze_drift(desired, actual)

        self.assertEqual(
            set(report.change_counts),
            {"added", "removed", "modified"},
        )

    def test_invalid_input_type_is_rejected(self):
        with self.assertRaises(TypeError):
            analyze_drift("hostname R1", "hostname R2")


if __name__ == "__main__":
    unittest.main()
