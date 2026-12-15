"""Backup and recovery tests using offline FRR evidence."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.config_audit.backup import BackupError, BackupRepository
from scripts.config_audit.normalizer import normalize_frr_config
from scripts.network import three_node_backup as backup
from scripts.network.three_node import restorable, validate_target


ROOT = Path(__file__).resolve().parents[2]
STAMP = "20261215T143753059079Z"
CAPTURE = ROOT / "reports/recovery/20261209-pre-reconcile-100342/R1-running-config.txt"


class BackupSetTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.folder = backup.ROOT / "R1" / STAMP
        self.running = CAPTURE.read_text(encoding="utf-8").replace("H1-LAN", "SAVED-LAN")
        self.container = "a" * 64
        self.files = {
            "frr.conf": b"hostname R1\n", "daemons": b"ospfd=yes\n",
            "vtysh.conf": b"service integrated-vtysh-config\n",
        }

    def capture(self, action="capture", replaced=False):
        def copy(command, source, dest):
            self.assertEqual(command, "cp")
            name = Path(dest).name
            self.assertEqual(source, f"{self.container}:/etc/frr/{name}")
            Path(dest).write_bytes(self.files[name])
            Path(dest).chmod(0o640)

        ids = [self.container, "b" * 64 if replaced else self.container]
        with (patch.object(backup, "identify", side_effect=ids),
              patch.object(backup, "docker", side_effect=copy),
              patch.object(backup, "read_runtime", return_value=("FRRouting 10.7", self.running))):
            return backup.run(action, "R1", STAMP)

    def test_backup_keeps_runtime_and_startup_separate(self):
        captured = self.capture()
        self.assertEqual(captured, backup.run("verify", "R1", STAMP))
        self.assertEqual(captured["verified_files"], 5)
        self.assertEqual(captured["restored_files"], 3)
        self.assertNotIn("candidate", captured)
        manifest = json.loads((self.folder / "manifest.json").read_bytes())
        self.assertEqual(manifest["backup"]["backup_type"], "filesystem+runtime")
        self.assertEqual((self.folder / "config/frr.conf").read_bytes(), self.files["frr.conf"])
        saved = backup.run("prepare", "R1", STAMP)
        self.assertIn("description SAVED-LAN", saved["candidate"])
        self.assertNotIn("Current configuration:", saved["candidate"])
        self.assertEqual(validate_target("R1", saved["candidate"]).entries,
                         normalize_frr_config(self.running, evidence=True).entries)

    def test_preview_leaves_no_backup(self):
        self.assertEqual(self.capture("preview")["verified_files"], 5)
        self.assertFalse(backup.ROOT.exists())

    def test_replaced_container_never_publishes(self):
        with self.assertRaises(ValueError):
            self.capture(replaced=True)
        self.assertFalse(self.folder.exists())

    def test_existing_set_is_never_overwritten(self):
        result = self.capture()
        with self.assertRaises(FileExistsError):
            self.capture()
        self.assertEqual(backup.run("verify", "R1", STAMP), result)

    def test_tampered_payload_or_metadata_rejected_before_recovery(self):
        self.capture()
        for relative in sorted(backup.EXPECTED | {"manifest.json", "SHA256SUMS"}):
            with self.subTest(path=relative):
                path = self.folder / relative
                original = path.read_bytes()
                path.write_bytes(original + b"x")
                with self.assertRaises(BackupError):
                    backup.run("prepare", "R1", STAMP)
                path.write_bytes(original)

    def test_filesystem_only_archive_is_not_a_runtime_candidate(self):
        config = Path("source")
        config.mkdir()
        for name, data in self.files.items():
            (config / name).write_bytes(data)
        BackupRepository(backup.ROOT).create_backup(config, "R1", STAMP)
        with self.assertRaisesRegex(ValueError, "exactly five"):
            backup.run("prepare", "R1", STAMP)

    def test_invalid_device_or_set_and_linked_directory_fail(self):
        for device, stamp in (("H1", STAMP), ("R1", ".."), ("R1", "latest")):
            with self.assertRaises(ValueError):
                backup.run("prepare", device, stamp)
        self.capture()
        target = backup.ROOT / "alternate"
        self.folder.parent.rename(target)
        self.folder.parent.symlink_to(target.resolve(), target_is_directory=True)
        with self.assertRaises(ValueError):
            backup.run("prepare", "R1", STAMP)

    def test_unsupported_or_mismatched_runtime_cannot_be_applied(self):
        for malformed in (
            self.running.replace("hostname R1", "hostname R2"),
            self.running.replace("log stdout", "log stdout\nwrite memory"),
            self.running.replace(" ip ospf passive", "", 1),
            self.running.replace("\nend", ""),
        ):
            with self.assertRaises(ValueError):
                backup.recovery_candidate("R1", malformed.encode())

    def test_only_supported_drift_is_restorable(self):
        def parse(text):
            return normalize_frr_config(text, evidence=True)

        target = parse(self.running)
        for changed in (
            self.running.replace("description SAVED-LAN", "description WRONG"),
            self.running.replace(" ip ospf passive\n", "", 1),
        ):
            self.assertTrue(restorable(target, parse(changed)))
        for conflict in (
            self.running.replace("10.10.1.1/24", "10.10.1.9/24"),
            self.running.replace("description SAVED-LAN", "description A\n description B"),
            self.running.replace("ip ospf area 0.0.0.0", "ip ospf area 0.0.0.1"),
        ):
            self.assertFalse(restorable(target, parse(conflict)))
