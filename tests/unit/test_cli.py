"""Unit tests for NetConfig Auditor CLI."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts.config_audit.cli import main


class TestNetConfigCLI(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.desired = self.root / "desired.conf"
        self.desired.write_text(
            "hostname R1\n",
            encoding="utf-8",
        )

        self.run_dir = self.root / "RUN-001"
        self.run_dir.mkdir()

        self.evidence = self.run_dir / "running-config.txt"
        self.evidence.write_text(
            "Run ID: RUN-001\n"
            "Current configuration:\n"
            "hostname R1\n",
            encoding="utf-8",
        )

        self.output = self.root / "reports"

    def tearDown(self):
        self.temp_dir.cleanup()

    def audit_args(self):
        return [
            "audit",
            "--device", "R1",
            "--desired", str(self.desired),
            "--evidence", str(self.evidence),
            "--output", str(self.output),
        ]

    def validate_args(self):
        return [
            "validate",
            "--desired", str(self.desired),
            "--evidence", str(self.evidence),
        ]

    def test_compliant_audit_returns_zero(self):
        result = main(self.audit_args())

        self.assertEqual(result, 0)
        self.assertTrue(
            (self.output / "RUN-001.json").is_file()
        )

    def test_drift_audit_returns_one(self):
        self.evidence.write_text(
            "Run ID: RUN-001\n"
            "Current configuration:\n"
            "hostname R2\n",
            encoding="utf-8",
        )

        result = main(self.audit_args())

        self.assertEqual(result, 1)

        report = json.loads(
            (self.output / "RUN-001.json").read_text(
                encoding="utf-8"
            )
        )

        self.assertEqual(report["result"]["status"], "drift")

    def test_validate_returns_zero_for_valid_inputs(self):
        result = main(self.validate_args())

        self.assertEqual(result, 0)
        self.assertFalse(self.output.exists())

    def test_invalid_evidence_returns_two(self):
        self.evidence.write_text(
            "hostname R1\n",
            encoding="utf-8",
        )

        result = main(self.validate_args())

        self.assertEqual(result, 2)

    def test_missing_desired_returns_two(self):
        args = self.validate_args()
        args[args.index("--desired") + 1] = str(
            self.root / "missing.conf"
        )

        result = main(args)

        self.assertEqual(result, 2)

    def test_existing_report_is_preserved(self):
        self.output.mkdir()
        existing = self.output / "RUN-001.json"
        existing.write_text("PRESERVE", encoding="utf-8")

        result = main(self.audit_args())

        self.assertEqual(result, 2)
        self.assertEqual(
            existing.read_text(encoding="utf-8"),
            "PRESERVE",
        )

    def test_explicit_run_id_is_used(self):
        args = self.audit_args()
        args.extend(["--run-id", "CUSTOM-001"])

        result = main(args)

        self.assertEqual(result, 0)
        self.assertTrue(
            (self.output / "CUSTOM-001.json").is_file()
        )

    def test_path_traversal_run_id_is_rejected(self):
        args = self.audit_args()
        args.extend(["--run-id", "../outside"])

        result = main(args)

        self.assertEqual(result, 2)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
