import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app, require_api_token


class TestAuditDetailAPI(unittest.TestCase):

    def setUp(self):
        app.dependency_overrides[require_api_token] = lambda: None
        self.temp_dir = tempfile.TemporaryDirectory()
        self.reports_root = Path(self.temp_dir.name) / "reports"
        self.reports_root.mkdir()

        self.had_previous_root = hasattr(app.state, "reports_root")
        self.previous_root = getattr(app.state, "reports_root", None)
        app.state.reports_root = self.reports_root

        self.client = TestClient(
            app,
            raise_server_exceptions=False,
        )

    def tearDown(self):
        app.dependency_overrides.pop(require_api_token, None)
        self.client.close()

        if self.had_previous_root:
            app.state.reports_root = self.previous_root
        else:
            del app.state.reports_root

        self.temp_dir.cleanup()

    def write_report(
        self,
        relative_path,
        run_id,
        device,
        status="drift",
    ):
        changes = []

        if status == "drift":
            changes = [{
                "change_type": "added",
                "path": ["interface"],
                "command": "interface lo",
                "line_number": 9,
                "previous_command": None,
            }]

        report = {
            "schema_version": "1.1",
            "audit": {
                "run_id": run_id,
                "device": device,
                "generated_at": "2026-12-03T08:00:00+00:00",
                "evidence_source": "data/raw/running-config.txt",
            },
            "configuration": {
                "desired_entries": 5,
                "actual_entries": 6 if status == "drift" else 5,
                "exact_matches": 5,
            },
            "result": {
                "status": status,
                "compliance_score_percent": 80.0 if status == "drift" else 100.0,
                "total_changes": len(changes),
                "change_counts": {
                    "added": len(changes),
                    "removed": 0,
                    "modified": 0,
                },
            },
            "hashes": {
                "desired_sha256": "a" * 64,
                "actual_sha256": "b" * 64 if status == "drift" else "a" * 64,
            },
            "evidence_integrity": {
                "raw_sha256": "c" * 64,
                "size_bytes": 344,
            },
            "changes": changes,
        }

        path = self.reports_root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report), encoding="utf-8")
        return path

    def test_detail_returns_complete_report(self):
        self.write_report(
            "R1/drift.json",
            "RUN-001",
            "R1",
            "drift",
        )

        response = self.client.get(
            "/api/v1/audits/R1/RUN-001"
        )

        self.assertEqual(response.status_code, 200)

        payload = response.json()

        self.assertEqual(payload["device"], "R1")
        self.assertEqual(payload["run_id"], "RUN-001")
        self.assertEqual(payload["report_path"], "R1/drift.json")
        self.assertEqual(payload["status"], "drift")
        self.assertEqual(payload["compliance_score_percent"], 80.0)

        self.assertEqual(payload["total_changes"], 1)
        self.assertEqual(len(payload["changes"]), 1)
        self.assertEqual(
            payload["changes"][0]["command"],
            "interface lo",
        )

        self.assertEqual(payload["desired_sha256"], "a" * 64)
        self.assertEqual(payload["actual_sha256"], "b" * 64)
        self.assertEqual(payload["evidence_raw_sha256"], "c" * 64)
        self.assertEqual(payload["evidence_size_bytes"], 344)

    def test_detail_distinguishes_duplicate_run_id_across_devices(self):
        self.write_report(
            "R1/shared.json",
            "SHARED-001",
            "R1",
        )

        self.write_report(
            "R2/shared.json",
            "SHARED-001",
            "R2",
            "compliant",
        )

        response = self.client.get(
            "/api/v1/audits/R2/SHARED-001"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["device"], "R2")
        self.assertEqual(
            response.json()["report_path"],
            "R2/shared.json",
        )

    def test_detail_returns_not_found_for_unknown_report(self):
        response = self.client.get(
            "/api/v1/audits/R1/UNKNOWN-001"
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["detail"],
            "Audit report not found.",
        )

    def test_identical_copies_resolve_to_one_detail(self):
        for filename in ("first", "second"):
            self.write_report(f"R1/{filename}.json", "COPY", "R1")

        response = self.client.get("/api/v1/audits/R1/COPY")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["run_id"], "COPY")
        self.assertEqual(self.client.get("/api/v1/audits").json()["total"], 1)

    def test_detail_rejects_ambiguous_device_and_run_id(self):
        self.write_report(
            "R1/first.json",
            "DUPLICATE-001",
            "R1",
        )

        self.write_report(
            "R1/second.json",
            "DUPLICATE-001",
            "R1",
            "compliant",
        )

        response = self.client.get(
            "/api/v1/audits/R1/DUPLICATE-001"
        )

        self.assertEqual(response.status_code, 409)
        for url in (
            "/api/public/summary", "/api/v1/dashboard/summary",
            "/api/v1/audits?status=drift",
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 409)

        # An unrelated conflict must not break lookup by a different ID.
        self.write_report("R1/ok.json", "OTHER", "R1")
        self.assertEqual(self.client.get("/api/v1/audits/R1/OTHER").status_code, 200)

    def test_compatible_versions_share_summary_list_and_detail(self):
        legacy = self.write_report("old.json", "REPLAY", "R1")
        raw = json.loads(legacy.read_text(encoding="utf-8"))
        raw["schema_version"] = "1.0"
        raw.pop("evidence_integrity")
        raw["audit"]["generated_at"] = "2026-12-09T08:00:00Z"
        legacy.write_text(json.dumps(raw), encoding="utf-8")
        self.write_report("new.json", "REPLAY", "R1")
        self.write_report("other.json", "OTHER", "R1", "compliant")

        summary = self.client.get("/api/public/summary").json()
        private = self.client.get("/api/v1/dashboard/summary").json()
        # Public JSON and the private response model use +00:00 and Z for UTC.
        self.assertEqual(
            datetime.fromisoformat(summary["latest_audit_at"]),
            datetime.fromisoformat(private["latest_audit_at"]),
        )
        self.assertEqual(summary, {**private, "latest_audit_at": summary["latest_audit_at"]})
        self.assertEqual(summary["total_audits"], 2)
        self.assertEqual(summary["average_compliance_score_percent"], 90)
        self.assertEqual(private["latest_audit_at"], "2026-12-03T08:00:00Z")
        public = self.client.get("/api/public/summary?include_counts=true").json()
        self.assertEqual(public, {**summary, "report_files": 3, "evidence_sources": 1})
        page = self.client.get("/api/v1/audits?status=drift&offset=1").json()
        self.assertEqual(page["total"], 1)
        self.assertEqual(page["items"], [])
        detail = self.client.get("/api/v1/audits/R1/REPLAY")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["report_path"], "new.json")
        self.assertEqual(detail.json()["evidence_raw_sha256"], "c" * 64)

    def test_detail_handles_invalid_report(self):
        invalid_report = self.reports_root / "broken.json"
        invalid_report.write_text(
            "{invalid json",
            encoding="utf-8",
        )

        response = self.client.get(
            "/api/v1/audits/R1/RUN-001"
        )

        self.assertEqual(response.status_code, 500)


if __name__ == "__main__":
    unittest.main()
