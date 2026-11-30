"""Unit tests for remediation planning CLI."""

import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path

from scripts.config_audit.cli import main


class TestRemediationCLI(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.desired = self.root / "desired.conf"
        self.evidence = self.root / "running-config.txt"

        self.desired.write_text(
            "hostname R1\nlog stdout\n",
            encoding="utf-8",
        )

        self.evidence.write_text(
            "Current configuration:\n"
            "hostname OLD\n"
            "log stdout\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def execute(self, extra_args=None):
        args = [
            "remediation",
            "plan",
            "--desired", str(self.desired),
            "--evidence", str(self.evidence),
            "--device", "R1",
        ]

        if extra_args:
            args.extend(extra_args)

        stdout = StringIO()
        stderr = StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(args)

        return result, stdout.getvalue(), stderr.getvalue()

    def test_compliant_configuration_returns_zero(self):
        self.evidence.write_text(
            "Current configuration:\n"
            "hostname R1\n"
            "log stdout\n",
            encoding="utf-8",
        )

        result, output, _ = self.execute()

        self.assertEqual(result, 0)
        self.assertIn("COMPLIANT", output)
        self.assertIn("Total actions: 0", output)
        self.assertIn("Approval required: NO", output)

    def test_allowlisted_plan_returns_ready(self):
        result, output, _ = self.execute([
            "--allow-remove", "hostname OLD",
            "--allow-add", "hostname R1",
        ])

        self.assertEqual(result, 0)
        self.assertIn("Status: READY", output)
        self.assertIn("Operation: REMOVE", output)
        self.assertIn("Operation: ADD", output)
        self.assertIn("Approval required: YES", output)

    def test_missing_allowlist_blocks_plan(self):
        result, output, _ = self.execute()

        self.assertEqual(result, 1)
        self.assertIn("Status: BLOCKED", output)
        self.assertIn("Blocked actions: 2", output)

    def test_blocked_commands_are_hidden(self):
        result, output, _ = self.execute()

        self.assertEqual(result, 1)
        self.assertNotIn("hostname OLD", output)
        self.assertNotIn("hostname R1", output)
        self.assertIn("[HIDDEN - BLOCKED]", output)

    def test_shell_metacharacter_allowlist_is_rejected(self):
        result, _, error = self.execute([
            "--allow-add", "hostname R1; reload",
        ])

        self.assertEqual(result, 2)
        self.assertIn("Unsafe command format", error)

    def test_sensitive_runtime_command_is_not_disclosed(self):
        secret = "NCA_TEST_SECRET_12345"

        self.evidence.write_text(
            "Current configuration:\n"
            "hostname OLD\n"
            "log stdout\n"
            f"username admin password {secret}\n",
            encoding="utf-8",
        )

        result, output, error = self.execute()

        self.assertEqual(result, 1)
        self.assertNotIn(secret, output + error)
        self.assertIn("Status: BLOCKED", output)
        self.assertIn("[HIDDEN - BLOCKED]", output)

    def test_json_report_is_written_successfully(self):
        report_dir = self.root / "reports"
        report_dir.mkdir()
        report_path = report_dir / "REM-CLI-001.json"

        result, output, _ = self.execute([
            "--allow-remove", "hostname OLD",
            "--allow-add", "hostname R1",
            "--report", str(report_path),
            "--run-id", "REM-CLI-001",
        ])

        self.assertEqual(result, 0)
        self.assertTrue(report_path.is_file())
        self.assertIn("Report:", output)

        report = json.loads(
            report_path.read_text(encoding="utf-8")
        )

        self.assertEqual(
            report["remediation"]["run_id"],
            "REM-CLI-001",
        )
        self.assertFalse(
            report["result"]["execution_enabled"]
        )

    def test_blocked_plan_report_redacts_commands(self):
        report_dir = self.root / "reports"
        report_dir.mkdir()
        report_path = report_dir / "REM-BLOCKED.json"

        result, _, _ = self.execute([
            "--report", str(report_path),
            "--run-id", "REM-BLOCKED",
        ])

        self.assertEqual(result, 1)

        report = json.loads(
            report_path.read_text(encoding="utf-8")
        )

        self.assertEqual(
            report["result"]["status"],
            "blocked",
        )

        serialized = report_path.read_text(encoding="utf-8")

        self.assertNotIn("hostname OLD", serialized)
        self.assertNotIn("hostname R1", serialized)

    def test_existing_json_report_is_never_overwritten(self):
        report_dir = self.root / "reports"
        report_dir.mkdir()
        report_path = report_dir / "REM-EXISTING.json"

        report_path.write_text(
            "original report",
            encoding="utf-8",
        )

        result, _, error = self.execute([
            "--allow-remove", "hostname OLD",
            "--allow-add", "hostname R1",
            "--report", str(report_path),
            "--run-id", "REM-EXISTING",
        ])

        self.assertEqual(result, 2)
        self.assertIn("File exists", error)
        self.assertEqual(
            report_path.read_text(encoding="utf-8"),
            "original report",
        )

    def test_report_requires_run_id(self):
        report_dir = self.root / "reports"
        report_dir.mkdir()

        result, _, error = self.execute([
            "--report", str(report_dir / "report.json"),
        ])

        self.assertEqual(result, 2)
        self.assertIn("--run-id is required", error)

    def test_run_id_requires_report(self):
        result, _, error = self.execute([
            "--run-id", "REM-001",
        ])

        self.assertEqual(result, 2)
        self.assertIn("--report is required", error)

    def test_report_missing_parent_is_rejected(self):
        missing = self.root / "missing" / "report.json"

        result, _, error = self.execute([
            "--report", str(missing),
            "--run-id", "REM-MISSING",
        ])

        self.assertEqual(result, 2)
        self.assertIn("parent directory", error)

    def test_output_uses_real_line_breaks(self):
        result, output, _ = self.execute([
            "--allow-remove", "hostname OLD",
            "--allow-add", "hostname R1",
        ])

        self.assertEqual(result, 0)
        self.assertIn("\nAction 1", output)
        self.assertIn("\n[PASS] Remediation plan generated.", output)
        self.assertNotIn(r"\nAction 1", output)
        self.assertNotIn(r"\n[PASS]", output)

    def test_invalid_evidence_is_rejected(self):
        self.evidence.write_text(
            "invalid configuration evidence\n",
            encoding="utf-8",
        )

        result, _, error = self.execute()

        self.assertEqual(result, 2)
        self.assertIn("Current configuration:", error)

    def test_plan_contains_configuration_hashes(self):
        result, output, _ = self.execute([
            "--allow-remove", "hostname OLD",
            "--allow-add", "hostname R1",
        ])

        self.assertEqual(result, 0)
        self.assertIn("Desired SHA256:", output)
        self.assertIn("Actual SHA256:", output)
        self.assertIn("Device: R1", output)


if __name__ == "__main__":
    unittest.main()
