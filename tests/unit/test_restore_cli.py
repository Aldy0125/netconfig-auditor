"""Unit tests for sandbox restoration CLI."""

import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path

from scripts.config_audit.backup import BackupRepository
from scripts.config_audit.cli import main


class TestRestoreCLI(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.source = self.root / "source"
        self.source.mkdir()

        for name in ("daemons", "frr.conf", "vtysh.conf"):
            (self.source / name).write_text(
                f"configuration: {name}\n",
                encoding="utf-8",
            )

        self.runtime = self.root / "runtime"
        self.runtime.mkdir()

        (self.runtime / "running-config.txt").write_text(
            "Current configuration:\nfrr version 10.7\n",
            encoding="utf-8",
        )

        (self.runtime / "version.txt").write_text(
            "FRRouting 10.7.1\n",
            encoding="utf-8",
        )

        self.backups = self.root / "backups"
        self.repository = BackupRepository(self.backups)

        record = self.repository.create_backup(
            self.source,
            "R1",
            "RESTORE-CLI-001",
            runtime_dir=self.runtime,
        )

        self.backup_path = Path(record.backup_path)
        self.sandbox = self.root / "sandbox"

    def tearDown(self):
        self.temp_dir.cleanup()

    def execute(self, args):
        stdout = StringIO()
        stderr = StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(args)

        return result, stdout.getvalue(), stderr.getvalue()

    def restore_args(self, backup=None, sandbox=None):
        return [
            "restore", "sandbox",
            "--backup", str(backup or self.backup_path),
            "--backups-root", str(self.backups),
            "--sandbox-root", str(sandbox or self.sandbox),
        ]

    def test_restore_sandbox_success(self):
        result, output, _ = self.execute(
            self.restore_args()
        )

        target = (
            self.sandbox / "R1" / "RESTORE-CLI-001"
        )

        self.assertEqual(result, 0)
        self.assertIn("Sandbox restoration completed", output)

        for name in ("daemons", "frr.conf", "vtysh.conf"):
            self.assertTrue((target / name).is_file())

        self.assertFalse(
            (target / "running-config.txt").exists()
        )

    def test_restore_rejects_backup_outside_repository(self):
        external = self.root / "external-backup"
        external.mkdir()

        result, _, error = self.execute(
            self.restore_args(backup=external)
        )

        self.assertEqual(result, 2)
        self.assertIn("inside the configured backup root", error)

    def test_restore_rejects_sandbox_outside_tmp(self):
        outside = Path.home() / "nca-restore-outside-test"

        result, _, error = self.execute(
            self.restore_args(sandbox=outside)
        )

        self.assertEqual(result, 2)
        self.assertIn("system temp directory", error)

    def test_existing_target_is_not_overwritten(self):
        self.sandbox.mkdir(mode=0o700)
        device_dir = self.sandbox / "R1"
        device_dir.mkdir(mode=0o700)

        target = device_dir / "RESTORE-CLI-001"
        target.mkdir(mode=0o700)

        marker = target / "preserve.txt"
        marker.write_text("preserve", encoding="utf-8")

        result, _, error = self.execute(
            self.restore_args()
        )

        self.assertEqual(result, 2)
        self.assertIn("already exists", error)
        self.assertEqual(
            marker.read_text(encoding="utf-8"),
            "preserve",
        )

    def test_tampered_backup_is_rejected(self):
        target = (
            self.sandbox / "R1" / "RESTORE-CLI-001"
        )

        target_file = self.backup_path / "config/frr.conf"
        original = target_file.read_bytes()

        tampered = b"X" + original[1:]

        if len(tampered) != len(original):
            raise SystemExit("[STOP] Tampering must preserve file size.")

        target_file.write_bytes(tampered)

        result, _, error = self.execute(
            self.restore_args()
        )

        self.assertEqual(result, 2)
        self.assertIn("SHA-256 mismatch", error)
        self.assertFalse(target.exists())

    def test_missing_backup_is_rejected(self):
        missing = self.backups / "R1" / "MISSING"

        result, _, error = self.execute(
            self.restore_args(backup=missing)
        )

        self.assertEqual(result, 2)
        self.assertTrue(error)

    def test_restore_uses_private_sandbox_permissions(self):
        result, _, _ = self.execute(
            self.restore_args()
        )

        self.assertEqual(result, 0)

        self.assertEqual(
            self.sandbox.stat().st_mode & 0o777,
            0o700,
        )

        device_dir = self.sandbox / "R1"

        self.assertEqual(
            device_dir.stat().st_mode & 0o777,
            0o700,
        )


if __name__ == "__main__":
    unittest.main()
