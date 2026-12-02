"""Integration tests for remediation execution CLI."""

import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch
from scripts.config_audit.remediation_adapter import MockFRRAdapter as RealMockFRRAdapter

from scripts.config_audit.cli import main, build_parser


class TestRemediationExecuteCLI(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.desired = self.root / "desired.conf"
        self.evidence = self.root / "running-config.txt"
        self.approvals = self.root / "approvals"
        self.backup_root = self.root / "backups"
        self.reports = self.root / "reports"

        self.approvals.mkdir()
        self.reports.mkdir()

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

        self.approval_path = self.approvals / "approval.json"

    def tearDown(self):
        self.temp.cleanup()

    def invoke(self, args):
        stdout = StringIO()
        stderr = StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(args)

        return result, stdout.getvalue(), stderr.getvalue()

    def execute_args(self, device="R1", run_id="RUN-001",
                     approval=None):

        approval = approval or self.approval_path

        return [
            "remediation", "execute",
            "--desired", str(self.desired),
            "--evidence", str(self.evidence),
            "--device", device,
            "--run-id", run_id,
            "--approval", str(approval),
            "--backup-root", str(self.backup_root),
            "--report-dir", str(self.reports),
            "--allow-add", "hostname R1",
            "--allow-remove", "hostname OLD",
            "--mock",
        ]

    def create_approval(self, device="R1", run_id="RUN-001"):
        args = [
            "approval", "create",
            "--desired", str(self.desired),
            "--evidence", str(self.evidence),
            "--device", device,
            "--run-id", run_id,
            "--approved-by", "operator-test",
            "--output", str(self.approval_path),
            "--allow-add", "hostname R1",
            "--allow-remove", "hostname OLD",
        ]

        result, output, error = self.invoke(args)

        self.assertEqual(result, 0, error)
        self.assertTrue(self.approval_path.is_file())

        return self.approval_path

    def test_execute_command_is_registered(self):
        parser = build_parser()

        args = parser.parse_args(self.execute_args())

        self.assertEqual(args.remediation_action, "execute")
        self.assertTrue(args.mock)
        self.assertTrue(callable(args.handler))

    def test_mock_flag_is_required(self):
        args = self.execute_args()
        args.remove("--mock")

        stderr = StringIO()
        with redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as context:
                build_parser().parse_args(args)

        self.assertEqual(context.exception.code, 2)
        self.assertIn(
            "the following arguments are required: --mock",
            stderr.getvalue(),
        )

    def test_live_option_is_not_supported(self):
        args = self.execute_args()
        args.append("--live")

        stderr = StringIO()
        with redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as context:
                build_parser().parse_args(args)

        self.assertEqual(context.exception.code, 2)
        self.assertIn(
            "unrecognized arguments: --live",
            stderr.getvalue(),
        )

    def test_invalid_approval_prevents_execution(self):
        self.approval_path.write_text(
            "invalid approval",
            encoding="utf-8",
        )

        result, _, error = self.invoke(
            self.execute_args()
        )

        self.assertEqual(result, 2)
        self.assertFalse(self.backup_root.exists())
        self.assertIn("approval", error.lower())

    def test_wrong_device_prevents_execution(self):
        self.create_approval(device="R1")

        result, output, error = self.invoke(
            self.execute_args(device="R2")
        )

        self.assertEqual(result, 1, error)
        self.assertIn("Status: FAILED", output)
        self.assertFalse(self.backup_root.exists())

    def test_successful_execution_creates_backup_and_report(self):
        self.create_approval()

        result, output, error = self.invoke(
            self.execute_args()
        )

        self.assertEqual(result, 0, error)
        self.assertIn("Status: SUCCESS", output)
        self.assertIn("Backup ID:", output)

        device_backup = self.backup_root / "R1"

        self.assertTrue(device_backup.is_dir())

        backup_directories = list(device_backup.iterdir())

        self.assertEqual(len(backup_directories), 1)
        self.assertTrue(
            (backup_directories[0] / "manifest.json").is_file()
        )
        self.assertTrue(
            (backup_directories[0] / "SHA256SUMS").is_file()
        )

        report_files = list(self.reports.glob("*.json"))

        self.assertEqual(len(report_files), 1)

        report = json.loads(
            report_files[0].read_text(encoding="utf-8")
        )

        self.assertEqual(
            report["result"]["status"],
            "success",
        )

        self.assertIn("Execution report:", output)


    def test_output_uses_real_line_breaks(self):
        self.create_approval()

        result, output, error = self.invoke(
            self.execute_args()
        )

        self.assertEqual(result, 0, error)
        self.assertIn(
            "\n[PASS] Remediation completed and compliance verified.",
            output,
        )
        self.assertNotIn(
            "\\n[PASS] Remediation completed and compliance verified.",
            output,
        )


    def test_expired_approval_prevents_execution(self):
        self.create_approval()

        payload = json.loads(
            self.approval_path.read_text(encoding="utf-8")
        )
        payload["approved_at"] = "2000-01-01T00:00:00+00:00"
        payload["expires_at"] = "2000-01-01T00:15:00+00:00"

        self.approval_path.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

        result, output, error = self.invoke(self.execute_args())

        self.assertEqual(result, 1, error)
        self.assertIn("Status: FAILED", output)
        self.assertFalse(self.backup_root.exists())

    def test_wrong_run_id_prevents_execution(self):
        self.create_approval()

        result, output, error = self.invoke(
            self.execute_args(run_id="RUN-002")
        )

        self.assertEqual(result, 1, error)
        self.assertIn("Status: FAILED", output)
        self.assertFalse(self.backup_root.exists())

    def test_changed_desired_configuration_invalidates_approval(self):
        self.create_approval()

        self.desired.write_text(
            "hostname R2\nlog stdout\n",
            encoding="utf-8",
        )

        args = self.execute_args()
        args[args.index("--allow-add") + 1] = "hostname R2"

        result, output, error = self.invoke(args)

        self.assertEqual(result, 1, error)
        self.assertIn("Status: FAILED", output)
        self.assertFalse(self.backup_root.exists())

    def test_changed_actual_configuration_invalidates_approval(self):
        self.create_approval()

        self.evidence.write_text(
            "Current configuration:\n"
            "hostname DIFFERENT\n"
            "log stdout\n",
            encoding="utf-8",
        )

        args = self.execute_args()
        args[args.index("--allow-remove") + 1] = "hostname DIFFERENT"

        result, output, error = self.invoke(args)

        self.assertEqual(result, 1, error)
        self.assertIn("Status: FAILED", output)
        self.assertFalse(self.backup_root.exists())

    def test_backup_verification_failure_stops_execution(self):
        self.create_approval()

        with patch(
            "scripts.config_audit.backup.BackupRepository.verify_backup",
            side_effect=OSError("Injected backup verification failure"),
        ):
            result, output, error = self.invoke(self.execute_args())

        self.assertEqual(result, 1, error)
        self.assertIn("Status: FAILED", output)
        self.assertIn("Applied actions: 0", output)
        self.assertTrue((self.backup_root / "R1").is_dir())

    def test_partial_execution_failure_rolls_back(self):
        self.create_approval()

        def failing_adapter(device, running_config):
            return RealMockFRRAdapter(
                device,
                running_config,
                fail_on_action_number=2,
            )

        with patch(
            "scripts.config_audit.cli.MockFRRAdapter",
            side_effect=failing_adapter,
        ):
            result, output, error = self.invoke(self.execute_args())

        self.assertEqual(result, 1, error)
        self.assertIn("Status: ROLLED_BACK", output)
        self.assertIn("Applied actions: 1", output)
        self.assertIn("[ROLLED BACK]", output)

    def test_failed_rollback_is_reported(self):
        self.create_approval()

        def failing_adapter(device, running_config):
            return RealMockFRRAdapter(
                device,
                running_config,
                fail_on_action_number=2,
                fail_restore=True,
            )

        with patch(
            "scripts.config_audit.cli.MockFRRAdapter",
            side_effect=failing_adapter,
        ):
            result, output, error = self.invoke(self.execute_args())

        self.assertEqual(result, 1, error)
        self.assertIn("Status: ROLLBACK_FAILED", output)
        self.assertIn("[CRITICAL]", output)

    def test_report_persistence_failure_is_reported(self):
        self.create_approval()

        args = self.execute_args()
        missing_report_dir = self.root / "missing-reports"
        args[args.index("--report-dir") + 1] = str(missing_report_dir)

        result, output, error = self.invoke(args)

        self.assertEqual(result, 1, error)
        self.assertIn("Status: SUCCESS", output)
        self.assertIn(
            "[WARNING] Remediation succeeded, but execution report could not be saved.",
            output,
        )
        self.assertNotIn("[PASS]", output)
        self.assertNotIn("[ERROR]", output)
        self.assertNotIn("Execution report:", output)

    def test_sensitive_execution_error_is_not_disclosed(self):
        self.create_approval()

        secret = "NCA_TEST_SECRET_98765"

        class SensitiveFailureAdapter(RealMockFRRAdapter):
            def apply_action(self, action):
                raise ValueError(f"password {secret}")

        with patch(
            "scripts.config_audit.cli.MockFRRAdapter",
            side_effect=SensitiveFailureAdapter,
        ):
            result, output, error = self.invoke(self.execute_args())

        self.assertEqual(result, 1, error)
        self.assertNotIn(secret, output + error)
        self.assertIn("Status: ROLLED_BACK", output)

        report_files = list(self.reports.glob("*.json"))
        self.assertEqual(len(report_files), 1)

        for report_path in report_files:
            report_content = report_path.read_text(
                encoding="utf-8"
            )
            self.assertNotIn(secret, report_content)


if __name__ == "__main__":
    unittest.main()
