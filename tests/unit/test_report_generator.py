"""Unit tests for JSON audit report generation."""

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.config_audit.compliance import evaluate_compliance
from scripts.config_audit.normalizer import normalize_frr_config
from scripts.config_audit.report_generator import (
    build_audit_report,
    serialize_audit_report,
    write_audit_report,
)


class TestAuditReportGenerator(unittest.TestCase):

    def setUp(self):
        self.desired = normalize_frr_config(
            "hostname R1\nlog stdout\n"
        )
        self.actual = normalize_frr_config(
            "hostname R1\nlog stdout\nservice integrated-vtysh-config\n"
        )
        self.compliance = evaluate_compliance(
            self.desired,
            self.actual,
        )

    def build_report(self, compliance=None, **kwargs):
        arguments = {
            "run_id": "NCA-TEST-001",
            "device": "R1",
            "evidence_source": "test/evidence.txt",
            "generated_at": "2026-11-27T10:00:00+00:00",
        }
        arguments.update(kwargs)

        return build_audit_report(
            compliance or self.compliance,
            **arguments,
        )

    def test_report_contains_required_metadata(self):
        report = self.build_report()

        self.assertEqual(report["schema_version"], "1.0")
        self.assertEqual(report["audit"]["run_id"], "NCA-TEST-001")
        self.assertEqual(report["audit"]["device"], "R1")
        self.assertEqual(
            report["audit"]["evidence_source"],
            "test/evidence.txt",
        )

    def test_report_contains_configuration_metrics(self):
        report = self.build_report()

        self.assertEqual(
            report["configuration"]["desired_entries"], 2
        )
        self.assertEqual(
            report["configuration"]["actual_entries"], 3
        )
        self.assertEqual(
            report["configuration"]["exact_matches"], 2
        )

    def test_report_contains_drift_status_and_score(self):
        report = self.build_report()

        self.assertEqual(report["result"]["status"], "drift")
        self.assertEqual(
            report["result"]["compliance_score_percent"],
            66.67,
        )

    def test_report_contains_hashes(self):
        report = self.build_report()

        self.assertEqual(
            len(report["hashes"]["desired_sha256"]), 64
        )
        self.assertEqual(
            len(report["hashes"]["actual_sha256"]), 64
        )

    def test_report_contains_change_details(self):
        report = self.build_report()

        self.assertEqual(len(report["changes"]), 1)
        change = report["changes"][0]

        self.assertEqual(change["change_type"], "added")
        self.assertEqual(
            change["command"],
            "service integrated-vtysh-config",
        )

    def test_all_change_categories_are_included(self):
        report = self.build_report()

        self.assertEqual(
            set(report["result"]["change_counts"]),
            {"added", "removed", "modified"},
        )

    def test_compliant_report_is_supported(self):
        compliance = evaluate_compliance(
            self.desired,
            self.desired,
        )

        report = self.build_report(compliance=compliance)

        self.assertEqual(report["result"]["status"], "compliant")
        self.assertEqual(
            report["result"]["compliance_score_percent"], 100.0
        )
        self.assertEqual(report["changes"], [])

    def test_default_timestamp_is_timezone_aware(self):
        report = build_audit_report(
            self.compliance,
            run_id="NCA-TEST-002",
            device="R1",
            evidence_source="test/evidence.txt",
        )

        parsed = datetime.fromisoformat(
            report["audit"]["generated_at"]
        )

        self.assertIsNotNone(parsed.tzinfo)

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            self.build_report(
                generated_at="2026-11-27T10:00:00"
            )

    def test_empty_metadata_is_rejected(self):
        with self.assertRaises(ValueError):
            build_audit_report(
                self.compliance,
                run_id=" ",
                device="R1",
                evidence_source="evidence.txt",
            )

    def test_json_serialization_round_trip(self):
        report = self.build_report()
        serialized = serialize_audit_report(report)
        restored = json.loads(serialized)

        self.assertEqual(restored, report)

    def test_report_is_written_to_file(self):
        report = self.build_report()

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "audit.json"

            result = write_audit_report(report, output)

            self.assertEqual(result, output)
            self.assertEqual(
                json.loads(output.read_text(encoding="utf-8")),
                report,
            )

    def test_existing_report_is_never_overwritten(self):
        report = self.build_report()

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "audit.json"
            output.write_text("PRESERVE", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                write_audit_report(report, output)

            self.assertEqual(
                output.read_text(encoding="utf-8"),
                "PRESERVE",
            )

    def test_invalid_report_type_is_rejected(self):
        with self.assertRaises(TypeError):
            serialize_audit_report("invalid")



    def test_evidence_integrity_metadata_is_included(self):
        report = self.build_report(
            evidence_raw_sha256="a" * 64,
            evidence_size_bytes=344,
        )

        self.assertEqual(report["schema_version"], "1.1")
        self.assertEqual(
            report["evidence_integrity"]["raw_sha256"],
            "a" * 64,
        )
        self.assertEqual(
            report["evidence_integrity"]["size_bytes"],
            344,
        )

    def test_invalid_evidence_hash_is_rejected(self):
        with self.assertRaises(ValueError):
            self.build_report(
                evidence_raw_sha256="invalid",
                evidence_size_bytes=344,
            )

    def test_negative_evidence_size_is_rejected(self):
        with self.assertRaises(ValueError):
            self.build_report(
                evidence_raw_sha256="a" * 64,
                evidence_size_bytes=-1,
            )

    def test_partial_evidence_metadata_is_rejected(self):
        with self.assertRaises(ValueError):
            self.build_report(
                evidence_raw_sha256="a" * 64,
            )


if __name__ == "__main__":
    unittest.main()
