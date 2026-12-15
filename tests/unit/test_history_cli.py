"""Unit tests for audit history CLI."""

import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path

from scripts.config_audit.cli import main


class TestAuditHistoryCLI(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.reports = self.root / "reports"
        self.reports.mkdir()

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_report(
        self,
        relative_path,
        run_id,
        device,
        status="compliant",
    ):
        drift = status == "drift"

        changes = []

        if drift:
            changes = [{
                "change_type": "added",
                "command": "interface lo",
                "line_number": 9,
                "path": [],
                "previous_command": None,
            }]

        report = {
            "schema_version": "1.1",
            "audit": {
                "run_id": run_id,
                "device": device,
                "generated_at": "2026-11-30T06:00:00+00:00",
                "evidence_source": "data/raw/running-config.txt",
            },
            "configuration": {
                "desired_entries": 5,
                "actual_entries": 6 if drift else 5,
                "exact_matches": 5,
            },
            "result": {
                "status": status,
                "compliance_score_percent": 83.33 if drift else 100.0,
                "total_changes": len(changes),
                "change_counts": {
                    "added": len(changes),
                    "removed": 0,
                    "modified": 0,
                },
            },
            "hashes": {
                "desired_sha256": "a" * 64,
                "actual_sha256": "b" * 64 if drift else "a" * 64,
            },
            "evidence_integrity": {
                "raw_sha256": "c" * 64,
                "size_bytes": 344,
            },
            "changes": changes,
        }

        path = self.reports / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(report),
            encoding="utf-8",
        )

        return path

    def execute(self, args):
        stdout = StringIO()
        stderr = StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(args)

        return result, stdout.getvalue(), stderr.getvalue()

    def test_history_list_displays_reports(self):
        self.write_report(
            "R1/baseline.json",
            "RUN-BASE",
            "R1",
        )
        self.write_report(
            "R1/drift.json",
            "RUN-DRIFT",
            "R1",
            "drift",
        )

        result, output, _ = self.execute([
            "history", "list",
            "--reports-root", str(self.reports),
        ])

        self.assertEqual(result, 0)
        self.assertIn("RUN-BASE", output)
        self.assertIn("RUN-DRIFT", output)
        self.assertIn("COMPLIANT", output)
        self.assertIn("DRIFT", output)

    def test_history_list_filters_device_and_status(self):
        self.write_report(
            "R1/baseline.json",
            "RUN-BASE",
            "R1",
        )
        self.write_report(
            "R1/drift.json",
            "RUN-DRIFT",
            "R1",
            "drift",
        )
        self.write_report(
            "R2/drift.json",
            "RUN-R2",
            "R2",
            "drift",
        )

        result, output, _ = self.execute([
            "history", "list",
            "--reports-root", str(self.reports),
            "--device", "R1",
            "--status", "drift",
        ])

        self.assertEqual(result, 0)
        self.assertIn("RUN-DRIFT", output)
        self.assertNotIn("RUN-BASE", output)
        self.assertNotIn("RUN-R2", output)

    def test_history_list_handles_empty_directory(self):
        result, output, _ = self.execute([
            "history", "list",
            "--reports-root", str(self.reports),
        ])

        self.assertEqual(result, 0)
        self.assertIn("No audit reports found", output)

    def test_list_counts_runs_and_preserves_access_to_every_export(self):
        first = self.write_report("one.json", "SAME", "R1")
        self.write_report("two.json", "SAME", "R1")
        args = ["history", "list", "--reports-root", str(self.reports)]
        self.assertIn("Total records: 1", self.execute(args)[1])
        self.assertIn("Total records: 2", self.execute(args + ["--all-versions"])[1])
        result, output, _ = self.execute([
            "history", "show", "--reports-root", str(self.reports),
            "--report", str(first),
        ])
        self.assertEqual(result, 0)
        self.assertIn("Report: one.json", output)

    def test_history_show_displays_report_details(self):
        path = self.write_report(
            "R1/drift.json",
            "RUN-DRIFT",
            "R1",
            "drift",
        )

        result, output, _ = self.execute([
            "history", "show",
            "--reports-root", str(self.reports),
            "--report", str(path),
        ])

        self.assertEqual(result, 0)
        self.assertIn("RUN-DRIFT", output)
        self.assertIn("DRIFT", output)
        self.assertIn("interface lo", output)
        self.assertIn("83.33%", output)

    def test_history_show_uses_exact_report_path(self):
        self.write_report(
            "R1/report.json",
            "DUPLICATE-ID",
            "R1",
        )
        selected = self.write_report(
            "R2/report.json",
            "DUPLICATE-ID",
            "R2",
        )

        result, output, _ = self.execute([
            "history", "show",
            "--reports-root", str(self.reports),
            "--report", str(selected),
        ])

        self.assertEqual(result, 0)
        self.assertIn("Device: R2", output)

    def test_history_show_rejects_path_outside_reports_root(self):
        outside = self.root / "outside.json"
        outside.write_text("{}", encoding="utf-8")

        result, _, error = self.execute([
            "history", "show",
            "--reports-root", str(self.reports),
            "--report", str(outside),
        ])

        self.assertEqual(result, 2)
        self.assertIn("inside the reports root", error)

    def test_history_show_rejects_missing_report(self):
        missing = self.reports / "missing.json"

        result, _, error = self.execute([
            "history", "show",
            "--reports-root", str(self.reports),
            "--report", str(missing),
        ])

        self.assertEqual(result, 2)
        self.assertIn("does not exist", error)


if __name__ == "__main__":
    unittest.main()
