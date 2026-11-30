"""Unit tests for backup CLI."""

import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path

from scripts.config_audit.cli import main


class TestBackupCLI(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.source = self.root / "source"
        self.source.mkdir()

        for name in ("daemons", "frr.conf", "vtysh.conf"):
            (self.source / name).write_text(
                f"test configuration: {name}\n",
                encoding="utf-8",
            )

        self.backups = self.root / "backups"

    def tearDown(self):
        self.temp_dir.cleanup()

    def execute(self, args):
        stdout = StringIO()
        stderr = StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(args)

        return result, stdout.getvalue(), stderr.getvalue()

    def create_args(self):
        return [
            "backup", "create",
            "--source-dir", str(self.source),
            "--device", "R1",
            "--backup-id", "BACKUP-001",
            "--backups-root", str(self.backups),
        ]

    def test_backup_create_success(self):
        result, output, _ = self.execute(self.create_args())

        self.assertEqual(result, 0)
        self.assertIn("BACKUP-001", output)
        self.assertIn("Backup created successfully", output)

        self.assertTrue(
            (
                self.backups / "R1" / "BACKUP-001"
                / "manifest.json"
            ).is_file()
        )

    def test_backup_verify_success(self):
        self.execute(self.create_args())

        path = self.backups / "R1" / "BACKUP-001"

        result, output, _ = self.execute([
            "backup", "verify",
            "--path", str(path),
            "--backups-root", str(self.backups),
        ])

        self.assertEqual(result, 0)
        self.assertIn("Backup integrity verified", output)

    def test_duplicate_backup_is_rejected(self):
        self.execute(self.create_args())

        result, _, error = self.execute(self.create_args())

        self.assertEqual(result, 2)
        self.assertIn("already exists", error)

    def test_missing_source_is_rejected(self):
        args = self.create_args()
        args[args.index("--source-dir") + 1] = str(
            self.root / "missing"
        )

        result, _, error = self.execute(args)

        self.assertEqual(result, 2)
        self.assertIn("unavailable", error)

    def test_backup_outside_root_is_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()

        result, _, error = self.execute([
            "backup", "verify",
            "--path", str(outside),
            "--backups-root", str(self.backups),
        ])

        self.assertEqual(result, 2)
        self.assertIn("inside the backups root", error)


    def test_backup_create_with_runtime_success(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        (runtime / "running-config.txt").write_text(
            "Current configuration:\nfrr version 10.7\n",
            encoding="utf-8",
        )
        (runtime / "version.txt").write_text(
            "FRRouting 10.7.1\n",
            encoding="utf-8",
        )

        result, output, _ = self.execute([
            "backup", "create",
            "--source-dir", str(self.source),
            "--runtime-dir", str(runtime),
            "--device", "R1",
            "--backup-id", "BACKUP-FULL-CLI",
            "--backups-root", str(self.backups),
        ])

        self.assertEqual(result, 0)
        self.assertIn("BACKUP-FULL-CLI", output)

        backup_path = (
            self.backups / "R1" / "BACKUP-FULL-CLI"
        )

        manifest = json.loads(
            (backup_path / "manifest.json").read_text(
                encoding="utf-8"
            )
        )

        self.assertEqual(
            manifest["backup"]["backup_type"],
            "filesystem+runtime",
        )
        self.assertEqual(len(manifest["files"]), 5)


    def test_backup_create_with_runtime_success(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        (runtime / "running-config.txt").write_text(
            "Current configuration:\nfrr version 10.7\n",
            encoding="utf-8",
        )
        (runtime / "version.txt").write_text(
            "FRRouting 10.7.1\n",
            encoding="utf-8",
        )

        result, output, _ = self.execute([
            "backup", "create",
            "--source-dir", str(self.source),
            "--runtime-dir", str(runtime),
            "--device", "R1",
            "--backup-id", "BACKUP-FULL-CLI",
            "--backups-root", str(self.backups),
        ])

        self.assertEqual(result, 0)
        self.assertIn("BACKUP-FULL-CLI", output)

        backup_path = (
            self.backups / "R1" / "BACKUP-FULL-CLI"
        )

        manifest = json.loads(
            (backup_path / "manifest.json").read_text(
                encoding="utf-8"
            )
        )

        self.assertEqual(
            manifest["backup"]["backup_type"],
            "filesystem+runtime",
        )
        self.assertEqual(len(manifest["files"]), 5)


if __name__ == "__main__":
    unittest.main()
