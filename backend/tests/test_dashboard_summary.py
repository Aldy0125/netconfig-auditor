import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app, require_api_token


class TestDashboardSummary(unittest.TestCase):

    def setUp(self):
        app.dependency_overrides[require_api_token] = lambda: None
        self.temp_dir = tempfile.TemporaryDirectory()
        self.reports_root = Path(self.temp_dir.name) / "reports"
        self.reports_root.mkdir()

        self.had_previous_root = hasattr(
            app.state, "reports_root"
        )
        self.previous_root = getattr(
            app.state, "reports_root", None
        )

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
        status,
        score,
        generated_at,
    ):
        changes = []

        if status == "drift":
            changes = [{
                "change_type": "added",
                "path": [],
                "command": "interface lo",
                "line_number": 9,
                "previous_command": None,
            }]

        report = {
            "schema_version": "1.1",
            "audit": {
                "run_id": run_id,
                "device": device,
                "generated_at": generated_at,
                "evidence_source": "data/raw/running-config.txt",
            },
            "configuration": {
                "desired_entries": 5,
                "actual_entries": 6 if status == "drift" else 5,
                "exact_matches": 5,
            },
            "result": {
                "status": status,
                "compliance_score_percent": score,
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
        path.write_text(
            json.dumps(report),
            encoding="utf-8",
        )

        return path

    def test_summary_returns_correct_aggregates(self):
        self.write_report(
            "R1/compliant.json",
            "RUN-001",
            "R1",
            "compliant",
            100.0,
            "2026-12-01T08:00:00+00:00",
        )

        self.write_report(
            "R1/drift.json",
            "RUN-002",
            "R1",
            "drift",
            80.0,
            "2026-12-02T08:00:00+00:00",
        )

        self.write_report(
            "R2/invalid.json",
            "RUN-003",
            "R2",
            "invalid",
            60.0,
            "2026-12-03T08:00:00Z",
        )

        response = self.client.get(
            "/api/v1/dashboard/summary"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json(),
            {
                "total_audits": 3,
                "status_counts": {
                    "compliant": 1,
                    "drift": 1,
                    "invalid": 1,
                },
                "average_compliance_score_percent": 80.0,
                "devices_with_history": 2,
                "latest_audit_at": "2026-12-03T08:00:00Z",
            },
        )

    def test_summary_handles_empty_reports_directory(self):
        response = self.client.get(
            "/api/v1/dashboard/summary"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json(),
            {
                "total_audits": 0,
                "status_counts": {
                    "compliant": 0,
                    "drift": 0,
                    "invalid": 0,
                },
                "average_compliance_score_percent": None,
                "devices_with_history": 0,
                "latest_audit_at": None,
            },
        )

    def test_summary_handles_invalid_report(self):
        invalid_report = self.reports_root / "broken.json"
        invalid_report.write_text(
            "{invalid json",
            encoding="utf-8",
        )

        response = self.client.get(
            "/api/v1/dashboard/summary"
        )

        self.assertEqual(response.status_code, 500)


if __name__ == "__main__":
    unittest.main()
