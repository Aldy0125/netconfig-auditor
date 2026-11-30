"""Unit tests for safe sandbox restoration."""

import json
import tempfile
import unittest

from pathlib import Path

from scripts.config_audit.backup import BackupRepository
from scripts.config_audit.restore import (
    BackupRestorer,
    RestoreError,
)


class TestBackupRestorer(unittest.TestCase):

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
            "RESTORE-TEST-001",
            runtime_dir=self.runtime,
        )

        self.backup_path = Path(record.backup_path)
        self.restorer = BackupRestorer(self.backups)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_restore_configuration_successfully(self):
        target = self.root / "restore-output" / "R1"

        target.parent.mkdir()

        result = self.restorer.restore_to_directory(
            self.backup_path,
            target,
        )

        self.assertEqual(result.device, "R1")
        self.assertEqual(result.backup_id, "RESTORE-TEST-001")
        self.assertEqual(len(result.restored_files), 3)

        for name in ("daemons", "frr.conf", "vtysh.conf"):
            self.assertTrue((target / name).is_file())

    def test_restored_files_match_original_source(self):
        target = self.root / "restored"
        target.parent.mkdir(exist_ok=True)

        self.restorer.restore_to_directory(
            self.backup_path,
            target,
        )

        for name in ("daemons", "frr.conf", "vtysh.conf"):
            self.assertEqual(
                (self.source / name).read_bytes(),
                (target / name).read_bytes(),
            )

    def test_runtime_evidence_is_not_restored(self):
        target = self.root / "restored"
        target.parent.mkdir(exist_ok=True)

        self.restorer.restore_to_directory(
            self.backup_path,
            target,
        )

        self.assertFalse(
            (target / "running-config.txt").exists()
        )
        self.assertFalse(
            (target / "version.txt").exists()
        )

    def test_existing_target_is_never_overwritten(self):
        target = self.root / "existing"
        target.mkdir()

        marker = target / "preserve.txt"
        marker.write_text("preserve", encoding="utf-8")

        with self.assertRaises(FileExistsError):
            self.restorer.restore_to_directory(
                self.backup_path,
                target,
            )

        self.assertEqual(
            marker.read_text(encoding="utf-8"),
            "preserve",
        )

    def test_tampered_backup_is_rejected(self):
        target = self.root / "restored"

        (self.backup_path / "config/frr.conf").write_text(
            "tampered\n",
            encoding="utf-8",
        )

        with self.assertRaises(RestoreError):
            self.restorer.restore_to_directory(
                self.backup_path,
                target,
            )

        self.assertFalse(target.exists())

    def test_backup_outside_repository_is_rejected(self):
        external = self.root / "external-backup"
        external.mkdir()

        with self.assertRaises(RestoreError):
            self.restorer.restore_to_directory(
                external,
                self.root / "restored",
            )

    def test_target_inside_backup_repository_is_rejected(self):
        with self.assertRaises(RestoreError):
            self.restorer.restore_to_directory(
                self.backup_path,
                self.backups / "restore-output",
            )

    def test_missing_target_parent_is_rejected(self):
        with self.assertRaises(RestoreError):
            self.restorer.restore_to_directory(
                self.backup_path,
                self.root / "missing" / "restored",
            )


    def test_combined_backup_without_config_is_rejected(self):
        import hashlib

        manifest_path = self.backup_path / "manifest.json"

        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

        runtime_entries = [
            item for item in manifest["files"]
            if item["path"].startswith("runtime/")
        ]

        config_entries = [
            item for item in manifest["files"]
            if item["path"].startswith("config/")
        ]

        self.assertTrue(runtime_entries)
        self.assertTrue(config_entries)

        for item in config_entries:
            (self.backup_path / item["path"]).unlink()

        (self.backup_path / "config").rmdir()

        manifest["files"] = runtime_entries

        serialized = (
            json.dumps(
                manifest,
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
                allow_nan=False,
            ) + "\\n"
        )

        manifest_path.write_text(
            serialized,
            encoding="utf-8",
        )

        checksums = {
            item["path"]: hashlib.sha256(
                (self.backup_path / item["path"]).read_bytes()
            ).hexdigest()
            for item in runtime_entries
        }

        checksums["manifest.json"] = hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

        sums_content = "".join(
            f"{digest}  {name}\\n"
            for name, digest in sorted(checksums.items())
        )

        (self.backup_path / "SHA256SUMS").write_text(
            sums_content,
            encoding="utf-8",
        )

        target = self.root / "restored-incomplete"

        with self.assertRaises(RestoreError):
            self.restorer.restore_to_directory(
                self.backup_path,
                target,
            )

        self.assertFalse(target.exists())



if __name__ == "__main__":
    unittest.main()
