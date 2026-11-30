"""Unit tests for Automated Backup Engine."""

import json
import stat
import tempfile
import unittest

from pathlib import Path

from scripts.config_audit.backup import (
    BackupError,
    BackupRepository,
    DEFAULT_CONFIG_FILES,
)


class TestBackupRepository(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.source = self.root / "source"
        self.source.mkdir()

        self.backups = self.root / "backups"

        for name in DEFAULT_CONFIG_FILES:
            (self.source / name).write_text(
                f"test configuration: {name}\n",
                encoding="utf-8",
            )

        self.repository = BackupRepository(self.backups)

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_backup(self, backup_id="BACKUP-001"):
        return self.repository.create_backup(
            source_dir=self.source,
            device="R1",
            backup_id=backup_id,
        )

    def test_create_backup_successfully(self):
        result = self.create_backup()

        self.assertEqual(result.device, "R1")
        self.assertEqual(result.backup_id, "BACKUP-001")
        self.assertEqual(len(result.files), 3)

        backup_path = Path(result.backup_path)

        self.assertTrue((backup_path / "manifest.json").is_file())
        self.assertTrue((backup_path / "SHA256SUMS").is_file())

        for name in DEFAULT_CONFIG_FILES:
            self.assertTrue(
                (backup_path / "config" / name).is_file()
            )

    def test_manifest_contains_required_metadata(self):
        result = self.create_backup()

        manifest = json.loads(
            (
                Path(result.backup_path) / "manifest.json"
            ).read_text(encoding="utf-8")
        )

        self.assertEqual(manifest["schema_version"], "1.0")
        self.assertEqual(manifest["backup"]["device"], "R1")
        self.assertEqual(manifest["backup"]["backup_id"], "BACKUP-001")
        self.assertEqual(manifest["backup"]["backup_type"], "filesystem")
        self.assertEqual(len(manifest["files"]), 3)

    def test_backup_integrity_verification(self):
        result = self.create_backup()

        verification = self.repository.verify_backup(
            result.backup_path
        )

        self.assertEqual(verification.device, "R1")
        self.assertEqual(verification.backup_id, "BACKUP-001")
        self.assertEqual(verification.verified_files, 3)
        self.assertEqual(len(verification.manifest_sha256), 64)

    def test_existing_backup_is_never_overwritten(self):
        first = self.create_backup()

        original = (
            Path(first.backup_path) / "config" / "frr.conf"
        ).read_bytes()

        with self.assertRaises(FileExistsError):
            self.create_backup()

        self.assertEqual(
            (
                Path(first.backup_path) / "config" / "frr.conf"
            ).read_bytes(),
            original,
        )

    def test_tampered_configuration_is_detected(self):
        result = self.create_backup()

        target = (
            Path(result.backup_path) / "config" / "frr.conf"
        )

        target.write_text("modified\n", encoding="utf-8")

        with self.assertRaises(BackupError):
            self.repository.verify_backup(result.backup_path)

    def test_modified_checksum_file_is_detected(self):
        result = self.create_backup()

        sums = Path(result.backup_path) / "SHA256SUMS"
        sums.write_text("0" * 64 + "  config/daemons\n")

        with self.assertRaises(BackupError):
            self.repository.verify_backup(result.backup_path)

    def test_manifest_tampering_is_detected(self):
        result = self.create_backup()

        manifest_path = (
            Path(result.backup_path) / "manifest.json"
        )

        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

        manifest["backup"]["device"] = "R2"

        manifest_path.write_text(
            json.dumps(manifest),
            encoding="utf-8",
        )

        with self.assertRaises(BackupError):
            self.repository.verify_backup(result.backup_path)

    def test_unexpected_file_is_rejected(self):
        result = self.create_backup()

        unexpected = Path(result.backup_path) / "unexpected.txt"
        unexpected.write_text("unexpected", encoding="utf-8")

        with self.assertRaises(BackupError):
            self.repository.verify_backup(result.backup_path)

    def test_missing_source_file_is_rejected(self):
        (self.source / "frr.conf").unlink()

        with self.assertRaises(BackupError):
            self.create_backup()

    def test_source_symlink_is_rejected(self):
        target = self.root / "external.conf"
        target.write_text("external", encoding="utf-8")

        source_file = self.source / "frr.conf"
        source_file.unlink()
        source_file.symlink_to(target)

        with self.assertRaises(BackupError):
            self.create_backup()

    def test_invalid_device_name_is_rejected(self):
        with self.assertRaises(BackupError):
            self.repository.create_backup(
                self.source,
                "../R1",
            )

    def test_backup_permissions_are_restricted(self):
        result = self.create_backup()

        backup_path = Path(result.backup_path)

        self.assertEqual(
            stat.S_IMODE(backup_path.stat().st_mode),
            0o700,
        )

        for name in DEFAULT_CONFIG_FILES:
            mode = stat.S_IMODE(
                (
                    backup_path / "config" / name
                ).stat().st_mode
            )

            self.assertEqual(mode, 0o600)

    def test_source_files_are_not_modified(self):
        before = {
            name: (self.source / name).read_bytes()
            for name in DEFAULT_CONFIG_FILES
        }

        self.create_backup()

        after = {
            name: (self.source / name).read_bytes()
            for name in DEFAULT_CONFIG_FILES
        }

        self.assertEqual(before, after)


    def test_create_combined_filesystem_runtime_backup(self):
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

        result = self.repository.create_backup(
            source_dir=self.source,
            device="R1",
            backup_id="BACKUP-FULL-001",
            runtime_dir=runtime,
        )

        backup_path = Path(result.backup_path)

        self.assertEqual(len(result.files), 5)
        self.assertTrue(
            (backup_path / "runtime/running-config.txt").is_file()
        )
        self.assertTrue(
            (backup_path / "runtime/version.txt").is_file()
        )

    def test_combined_manifest_contains_runtime_metadata(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        for name in ("running-config.txt", "version.txt"):
            (runtime / name).write_text(
                f"runtime: {name}\n",
                encoding="utf-8",
            )

        result = self.repository.create_backup(
            self.source,
            "R1",
            "BACKUP-FULL-002",
            runtime_dir=runtime,
        )

        manifest = json.loads(
            (
                Path(result.backup_path) / "manifest.json"
            ).read_text(encoding="utf-8")
        )

        self.assertEqual(
            manifest["backup"]["backup_type"],
            "filesystem+runtime",
        )
        self.assertEqual(len(manifest["files"]), 5)

        paths = {item["path"] for item in manifest["files"]}

        self.assertIn("config/frr.conf", paths)
        self.assertIn("runtime/running-config.txt", paths)
        self.assertIn("runtime/version.txt", paths)

    def test_combined_backup_integrity_verification(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        for name in ("running-config.txt", "version.txt"):
            (runtime / name).write_text(
                f"runtime: {name}\n",
                encoding="utf-8",
            )

        result = self.repository.create_backup(
            self.source,
            "R1",
            "BACKUP-FULL-003",
            runtime_dir=runtime,
        )

        verification = self.repository.verify_backup(
            result.backup_path
        )

        self.assertEqual(verification.verified_files, 5)
        self.assertEqual(verification.backup_id, "BACKUP-FULL-003")

    def test_tampered_runtime_file_is_detected(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        for name in ("running-config.txt", "version.txt"):
            (runtime / name).write_text(
                f"runtime: {name}\n",
                encoding="utf-8",
            )

        result = self.repository.create_backup(
            self.source,
            "R1",
            "BACKUP-FULL-004",
            runtime_dir=runtime,
        )

        target = (
            Path(result.backup_path)
            / "runtime/running-config.txt"
        )
        target.write_text("tampered\n", encoding="utf-8")

        with self.assertRaises(BackupError):
            self.repository.verify_backup(result.backup_path)

    def test_missing_runtime_file_is_rejected(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        (runtime / "running-config.txt").write_text(
            "Current configuration:\nfrr version 10.7\n",
            encoding="utf-8",
        )

        with self.assertRaises(BackupError):
            self.repository.create_backup(
                self.source,
                "R1",
                "BACKUP-FULL-005",
                runtime_dir=runtime,
            )

    def test_runtime_directory_symlink_is_rejected(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        for name in ("running-config.txt", "version.txt"):
            (runtime / name).write_text(
                f"runtime: {name}\n",
                encoding="utf-8",
            )

        runtime_link = self.root / "runtime-link"
        runtime_link.symlink_to(runtime, target_is_directory=True)

        with self.assertRaises(BackupError):
            self.repository.create_backup(
                self.source,
                "R1",
                "BACKUP-FULL-006",
                runtime_dir=runtime_link,
            )


    def test_create_combined_filesystem_runtime_backup(self):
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

        result = self.repository.create_backup(
            source_dir=self.source,
            device="R1",
            backup_id="BACKUP-FULL-001",
            runtime_dir=runtime,
        )

        backup_path = Path(result.backup_path)

        self.assertEqual(len(result.files), 5)
        self.assertTrue(
            (backup_path / "runtime/running-config.txt").is_file()
        )
        self.assertTrue(
            (backup_path / "runtime/version.txt").is_file()
        )

    def test_combined_manifest_contains_runtime_metadata(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        for name in ("running-config.txt", "version.txt"):
            (runtime / name).write_text(
                f"runtime: {name}\n",
                encoding="utf-8",
            )

        result = self.repository.create_backup(
            self.source,
            "R1",
            "BACKUP-FULL-002",
            runtime_dir=runtime,
        )

        manifest = json.loads(
            (
                Path(result.backup_path) / "manifest.json"
            ).read_text(encoding="utf-8")
        )

        self.assertEqual(
            manifest["backup"]["backup_type"],
            "filesystem+runtime",
        )
        self.assertEqual(len(manifest["files"]), 5)

        paths = {item["path"] for item in manifest["files"]}

        self.assertIn("config/frr.conf", paths)
        self.assertIn("runtime/running-config.txt", paths)
        self.assertIn("runtime/version.txt", paths)

    def test_combined_backup_integrity_verification(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        for name in ("running-config.txt", "version.txt"):
            (runtime / name).write_text(
                f"runtime: {name}\n",
                encoding="utf-8",
            )

        result = self.repository.create_backup(
            self.source,
            "R1",
            "BACKUP-FULL-003",
            runtime_dir=runtime,
        )

        verification = self.repository.verify_backup(
            result.backup_path
        )

        self.assertEqual(verification.verified_files, 5)
        self.assertEqual(verification.backup_id, "BACKUP-FULL-003")

    def test_tampered_runtime_file_is_detected(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        for name in ("running-config.txt", "version.txt"):
            (runtime / name).write_text(
                f"runtime: {name}\n",
                encoding="utf-8",
            )

        result = self.repository.create_backup(
            self.source,
            "R1",
            "BACKUP-FULL-004",
            runtime_dir=runtime,
        )

        target = (
            Path(result.backup_path)
            / "runtime/running-config.txt"
        )
        target.write_text("tampered\n", encoding="utf-8")

        with self.assertRaises(BackupError):
            self.repository.verify_backup(result.backup_path)

    def test_missing_runtime_file_is_rejected(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        (runtime / "running-config.txt").write_text(
            "Current configuration:\nfrr version 10.7\n",
            encoding="utf-8",
        )

        with self.assertRaises(BackupError):
            self.repository.create_backup(
                self.source,
                "R1",
                "BACKUP-FULL-005",
                runtime_dir=runtime,
            )

    def test_runtime_directory_symlink_is_rejected(self):
        runtime = self.root / "runtime"
        runtime.mkdir()

        for name in ("running-config.txt", "version.txt"):
            (runtime / name).write_text(
                f"runtime: {name}\n",
                encoding="utf-8",
            )

        runtime_link = self.root / "runtime-link"
        runtime_link.symlink_to(runtime, target_is_directory=True)

        with self.assertRaises(BackupError):
            self.repository.create_backup(
                self.source,
                "R1",
                "BACKUP-FULL-006",
                runtime_dir=runtime_link,
            )


if __name__ == "__main__":
    unittest.main()
