import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app, require_api_token
from scripts.config_audit.backup import (
    BackupRepository,
    DEFAULT_CONFIG_FILES,
)


class TestBackupAPI(unittest.TestCase):

    def setUp(self):
        app.dependency_overrides[require_api_token] = lambda: None
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.backups_root = self.root / "backups"

        self.had_previous_root = hasattr(app.state, "backups_root")
        self.previous_root = getattr(app.state, "backups_root", None)
        app.state.backups_root = self.backups_root

        self.repository = BackupRepository(self.backups_root)
        self.client = TestClient(
            app,
            raise_server_exceptions=False,
        )

    def tearDown(self):
        app.dependency_overrides.pop(require_api_token, None)
        self.client.close()

        if self.had_previous_root:
            app.state.backups_root = self.previous_root
        else:
            del app.state.backups_root

        self.temp_dir.cleanup()

    def create_backup(
        self,
        device="R1",
        backup_id="BACKUP-001",
        include_runtime=False,
    ):
        source = self.root / f"source-{device}-{backup_id}"
        source.mkdir()

        for name in DEFAULT_CONFIG_FILES:
            (source / name).write_text(
                f"configuration: {name}\n",
                encoding="utf-8",
            )

        runtime = None

        if include_runtime:
            runtime = self.root / f"runtime-{device}-{backup_id}"
            runtime.mkdir()

            (runtime / "running-config.txt").write_text(
                "Current configuration:\nfrr version 10.7\n",
                encoding="utf-8",
            )
            (runtime / "version.txt").write_text(
                "FRRouting 10.7.1\n",
                encoding="utf-8",
            )

        return self.repository.create_backup(
            source_dir=source,
            device=device,
            backup_id=backup_id,
            runtime_dir=runtime,
        )

    def test_list_returns_verified_backup_metadata(self):
        self.create_backup("R1", "BACKUP-FS-001")
        self.create_backup(
            "R1",
            "BACKUP-FULL-001",
            include_runtime=True,
        )

        response = self.client.get("/api/v1/backups")

        self.assertEqual(response.status_code, 200)

        payload = response.json()
        self.assertEqual(payload["total"], 2)

        items = {
            item["backup_id"]: item
            for item in payload["items"]
        }

        filesystem = items["BACKUP-FS-001"]
        full = items["BACKUP-FULL-001"]

        self.assertEqual(filesystem["device"], "R1")
        self.assertEqual(filesystem["backup_type"], "filesystem")
        self.assertEqual(filesystem["file_count"], 3)
        self.assertEqual(filesystem["verified_files"], 3)
        self.assertEqual(filesystem["integrity_status"], "verified")

        self.assertEqual(full["backup_type"], "filesystem+runtime")
        self.assertEqual(full["file_count"], 5)
        self.assertEqual(full["verified_files"], 5)
        self.assertEqual(full["integrity_status"], "verified")
        self.assertGreater(full["total_size_bytes"], 0)

        self.assertNotIn(str(self.root), response.text)
        self.assertNotIn("source_directory", response.text)

    def test_device_filter_and_pagination(self):
        self.create_backup("R1", "R1-BACKUP-001")
        self.create_backup("R2", "R2-BACKUP-001")
        self.create_backup("R2", "R2-BACKUP-002")

        response = self.client.get(
            "/api/v1/backups",
            params={
                "device": "R2",
                "limit": 1,
                "offset": 1,
            },
        )

        self.assertEqual(response.status_code, 200)

        payload = response.json()
        self.assertEqual(payload["total"], 2)
        self.assertEqual(payload["limit"], 1)
        self.assertEqual(payload["offset"], 1)
        self.assertEqual(len(payload["items"]), 1)
        self.assertEqual(payload["items"][0]["device"], "R2")

    def test_tampered_backup_is_reported_as_failed(self):
        result = self.create_backup()

        target = Path(result.backup_path) / "config" / "frr.conf"
        target.write_text("tampered configuration\n", encoding="utf-8")

        response = self.client.get("/api/v1/backups")

        self.assertEqual(response.status_code, 200)

        item = response.json()["items"][0]

        self.assertEqual(item["integrity_status"], "failed")
        self.assertIsNone(item["verified_files"])
        self.assertIsNone(item["backup_type"])

    def test_invalid_manifest_is_reported_as_failed(self):
        result = self.create_backup()

        manifest = Path(result.backup_path) / "manifest.json"
        manifest.write_text("{invalid json", encoding="utf-8")

        response = self.client.get("/api/v1/backups")

        self.assertEqual(response.status_code, 200)

        item = response.json()["items"][0]

        self.assertEqual(item["backup_id"], "BACKUP-001")
        self.assertEqual(item["integrity_status"], "failed")
        self.assertIsNone(item["backup_type"])
        self.assertIsNone(item["created_at"])

    def test_symlink_backup_is_not_followed(self):
        device_dir = self.backups_root / "R1"
        device_dir.mkdir(parents=True)

        outside = self.root / "outside"
        outside.mkdir()

        link = device_dir / "LINKED-BACKUP"
        link.symlink_to(outside, target_is_directory=True)

        response = self.client.get("/api/v1/backups")

        self.assertEqual(response.status_code, 200)

        item = response.json()["items"][0]

        self.assertEqual(item["backup_id"], "LINKED-BACKUP")
        self.assertEqual(item["integrity_status"], "failed")
        self.assertIsNone(item["file_count"])

    def test_missing_repository_returns_empty_list(self):
        response = self.client.get("/api/v1/backups")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "items": [],
                "total": 0,
                "limit": 20,
                "offset": 0,
            },
        )

    def test_invalid_query_parameters_are_rejected(self):
        invalid_limit = self.client.get(
            "/api/v1/backups",
            params={"limit": 0},
        )
        blank_device = self.client.get(
            "/api/v1/backups",
            params={"device": " "},
        )

        self.assertEqual(invalid_limit.status_code, 422)
        self.assertEqual(blank_device.status_code, 422)


if __name__ == "__main__":
    unittest.main()
