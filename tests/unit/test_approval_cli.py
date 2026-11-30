"""Unit tests for remediation approval CLI."""

import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path

from scripts.config_audit.cli import main


class TestApprovalCLI(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.desired = self.root / "desired.conf"
        self.evidence = self.root / "running-config.txt"
        self.approvals = self.root / "approvals"

        self.approvals.mkdir()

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
        self.temp.cleanup()

    def execute(self, args):
        stdout = StringIO()
        stderr = StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(args)

        return result, stdout.getvalue(), stderr.getvalue()

    def create_args(
        self,
        output=None,
        device="R1",
        run_id="REM-CLI-001",
        ttl=15,
        add="hostname R1",
        remove="hostname OLD",
    ):
        output = output or self.approvals / "approval.json"

        args = [
            "approval", "create",
            "--desired", str(self.desired),
            "--evidence", str(self.evidence),
            "--device", device,
            "--run-id", run_id,
            "--approved-by", "operator-test",
            "--ttl-minutes", str(ttl),
            "--output", str(output),
        ]

        if add is not None:
            args.extend(["--allow-add", add])

        if remove is not None:
            args.extend(["--allow-remove", remove])

        return args

    def verify_args(
        self,
        approval,
        device="R1",
        run_id="REM-CLI-001",
        add="hostname R1",
        remove="hostname OLD",
    ):
        return [
            "approval", "verify",
            "--approval", str(approval),
            "--desired", str(self.desired),
            "--evidence", str(self.evidence),
            "--device", device,
            "--run-id", run_id,
            "--allow-add", add,
            "--allow-remove", remove,
        ]

    def create_valid_approval(self):
        path = self.approvals / "approval.json"

        result, output, error = self.execute(
            self.create_args(output=path)
        )

        self.assertEqual(result, 0, error)
        self.assertTrue(path.is_file())

        return path

    # 1. Successful creation

    def test_create_approval_successfully(self):
        path = self.approvals / "created.json"

        result, output, error = self.execute(
            self.create_args(output=path)
        )

        self.assertEqual(result, 0, error)
        self.assertTrue(path.is_file())
        self.assertIn("Approval record created", output)

        payload = json.loads(
            path.read_text(encoding="utf-8")
        )

        self.assertEqual(payload["device"], "R1")
        self.assertEqual(payload["run_id"], "REM-CLI-001")
        self.assertEqual(payload["approved_by"], "operator-test")

    # 2. BLOCKED plan rejected

    def test_create_blocked_plan_rejected(self):
        path = self.approvals / "blocked.json"

        result, output, _ = self.execute(
            self.create_args(
                output=path,
                add=None,
                remove=None,
            )
        )

        self.assertEqual(result, 1)
        self.assertIn("BLOCKED", output)
        self.assertFalse(path.exists())

    # 3. COMPLIANT plan rejected

    def test_create_compliant_plan_rejected(self):
        self.evidence.write_text(
            "Current configuration:\n"
            "hostname R1\n"
            "log stdout\n",
            encoding="utf-8",
        )

        path = self.approvals / "compliant.json"

        result, output, _ = self.execute(
            self.create_args(output=path)
        )

        self.assertEqual(result, 1)
        self.assertIn("COMPLIANT", output)
        self.assertFalse(path.exists())

    # 4. Duplicate approval file rejected

    def test_create_existing_file_is_never_overwritten(self):
        path = self.approvals / "existing.json"
        path.write_text("original", encoding="utf-8")

        result, _, error = self.execute(
            self.create_args(output=path)
        )

        self.assertEqual(result, 2)
        self.assertIn("File exists", error)
        self.assertEqual(
            path.read_text(encoding="utf-8"),
            "original",
        )

    # 5. Invalid TTL rejected

    def test_create_invalid_ttl_rejected(self):
        path = self.approvals / "invalid-ttl.json"

        result, _, error = self.execute(
            self.create_args(
                output=path,
                ttl=0,
            )
        )

        self.assertEqual(result, 2)
        self.assertIn("TTL", error)
        self.assertFalse(path.exists())

    # 6. Missing output directory rejected

    def test_create_missing_parent_rejected(self):
        path = self.root / "missing" / "approval.json"

        result, _, error = self.execute(
            self.create_args(output=path)
        )

        self.assertEqual(result, 2)
        self.assertIn("parent directory", error)

    # 7. Invalid Run ID rejected

    def test_create_path_traversal_run_id_rejected(self):
        result, _, error = self.execute(
            self.create_args(run_id="../INVALID")
        )

        self.assertEqual(result, 2)
        self.assertIn("safe filename component", error)

    # 8. Successful inspection

    def test_inspect_approval_successfully(self):
        path = self.create_valid_approval()

        result, output, error = self.execute([
            "approval", "inspect",
            "--approval", str(path),
        ])

        self.assertEqual(result, 0, error)
        self.assertIn("Record validation: PASS", output)
        self.assertIn("Device: R1", output)
        self.assertIn("operator-test", output)

    # 9. Invalid JSON inspection rejected

    def test_inspect_invalid_json_rejected(self):
        path = self.approvals / "invalid.json"
        path.write_text("{invalid", encoding="utf-8")

        result, _, error = self.execute([
            "approval", "inspect",
            "--approval", str(path),
        ])

        self.assertEqual(result, 2)
        self.assertIn("Invalid approval JSON", error)

    # 10. Symlink inspection rejected

    def test_inspect_symlink_rejected(self):
        original = self.create_valid_approval()
        link = self.approvals / "link.json"
        link.symlink_to(original)

        result, _, error = self.execute([
            "approval", "inspect",
            "--approval", str(link),
        ])

        self.assertEqual(result, 2)
        self.assertIn("approval file", error.lower())

    # 11. Successful verification

    def test_verify_approval_successfully(self):
        path = self.create_valid_approval()

        result, output, error = self.execute(
            self.verify_args(path)
        )

        self.assertEqual(result, 0, error)
        self.assertIn("Approval matches", output)
        self.assertIn("Verification only", output)

    # 12. Wrong device rejected

    def test_verify_wrong_device_rejected(self):
        path = self.create_valid_approval()

        result, _, error = self.execute(
            self.verify_args(path, device="R2")
        )

        self.assertEqual(result, 2)
        self.assertIn("device mismatch", error)

    # 13. Wrong Run ID rejected

    def test_verify_wrong_run_id_rejected(self):
        path = self.create_valid_approval()

        result, _, error = self.execute(
            self.verify_args(path, run_id="REM-OTHER")
        )

        self.assertEqual(result, 2)
        self.assertIn("run ID mismatch", error)

    # 14. Changed desired configuration rejected

    def test_verify_changed_desired_rejected(self):
        path = self.create_valid_approval()

        self.desired.write_text(
            "hostname R2\nlog stdout\n",
            encoding="utf-8",
        )

        result, _, error = self.execute(
            self.verify_args(
                path,
                add="hostname R2",
            )
        )

        self.assertEqual(result, 2)
        self.assertIn("Desired configuration changed", error)

    # 15. Changed actual configuration rejected

    def test_verify_changed_actual_rejected(self):
        path = self.create_valid_approval()

        self.evidence.write_text(
            "Current configuration:\n"
            "hostname OTHER\n"
            "log stdout\n",
            encoding="utf-8",
        )

        result, _, error = self.execute(
            self.verify_args(
                path,
                remove="hostname OTHER",
            )
        )

        self.assertEqual(result, 2)
        self.assertIn("Actual configuration changed", error)

    # 16. Modified plan fingerprint rejected

    def test_verify_tampered_plan_hash_rejected(self):
        path = self.create_valid_approval()

        payload = json.loads(
            path.read_text(encoding="utf-8")
        )

        payload["plan_sha256"] = "0" * 64

        path.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

        result, _, error = self.execute(
            self.verify_args(path)
        )

        self.assertEqual(result, 2)
        self.assertIn("plan has changed", error)

    # 17. Expired approval rejected

    def test_verify_expired_approval_rejected(self):
        path = self.create_valid_approval()

        payload = json.loads(
            path.read_text(encoding="utf-8")
        )

        payload["approved_at"] = "2020-01-01T00:00:00+00:00"
        payload["expires_at"] = "2020-01-01T00:15:00+00:00"

        path.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

        result, _, error = self.execute(
            self.verify_args(path)
        )

        self.assertEqual(result, 2)
        self.assertIn("expired", error)

    # 18. Current BLOCKED plan rejected

    def test_verify_blocked_current_plan_rejected(self):
        path = self.create_valid_approval()

        result, output, _ = self.execute([
            "approval", "verify",
            "--approval", str(path),
            "--desired", str(self.desired),
            "--evidence", str(self.evidence),
            "--device", "R1",
            "--run-id", "REM-CLI-001",
        ])

        self.assertEqual(result, 1)
        self.assertIn("BLOCKED", output)

    # 19. Current COMPLIANT plan rejected

    def test_verify_compliant_current_plan_rejected(self):
        path = self.create_valid_approval()

        self.evidence.write_text(
            "Current configuration:\n"
            "hostname R1\n"
            "log stdout\n",
            encoding="utf-8",
        )

        result, output, _ = self.execute(
            self.verify_args(path)
        )

        self.assertEqual(result, 1)
        self.assertIn("COMPLIANT", output)

    # 20. Invalid evidence rejected

    def test_verify_invalid_evidence_rejected(self):
        path = self.create_valid_approval()

        self.evidence.write_text(
            "invalid evidence\n",
            encoding="utf-8",
        )

        result, _, error = self.execute(
            self.verify_args(path)
        )

        self.assertEqual(result, 2)
        self.assertIn("Current configuration:", error)


if __name__ == "__main__":
    unittest.main()
