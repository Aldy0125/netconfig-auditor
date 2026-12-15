"""Unit tests for centralized audit history."""

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from scripts.config_audit.history import (
    AuditHistoryError,
    AuditHistoryRepository,
    AuditRunConflict,
    unique_runs,
)


def make_report(
    schema="1.1",
    run_id="RUN-001",
    device="R1",
    generated_at="2026-11-30T06:00:00+00:00",
    drift=False,
):
    changes = []

    if drift:
        changes = [{
            "change_type": "added",
            "command": "interface lo",
            "line_number": 9,
            "path": [],
            "previous_command": None,
        }]

    report = {
        "schema_version": schema,
        "audit": {
            "run_id": run_id,
            "device": device,
            "generated_at": generated_at,
            "evidence_source": "data/raw/R1/running-config.txt",
        },
        "configuration": {
            "desired_entries": 5,
            "actual_entries": 6 if drift else 5,
            "exact_matches": 5,
        },
        "result": {
            "status": "drift" if drift else "compliant",
            "compliance_score_percent": 71.43 if drift else 100.0,
            "total_changes": len(changes),
            "change_counts": {
                "added": len(changes),
                "removed": 0,
                "modified": 0,
            },
        },
        "hashes": {
            "desired_sha256": "a" * 64,
            "actual_sha256": "b" * 64 if drift else "a" * 64,
        },
        "changes": changes,
    }

    if schema == "1.1":
        report["evidence_integrity"] = {
            "raw_sha256": "c" * 64,
            "size_bytes": 344,
        }

    return report


class TestAuditHistoryRepository(unittest.TestCase):

    def write_report(self, root, relative_path, report):
        path = root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(report),
            encoding="utf-8",
        )
        return path

    def test_discovers_schema_10_and_11(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            self.write_report(
                root, "old/report.json",
                make_report(schema="1.0"),
            )
            self.write_report(
                root, "new/report.json",
                make_report(schema="1.1"),
            )

            records = AuditHistoryRepository(root).list_records()

            self.assertEqual(len(records), 2)
            self.assertEqual(
                {record.schema_version for record in records},
                {"1.0", "1.1"},
            )
            runs = unique_runs(records)
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0].schema_version, "1.1")
            self.assertEqual(unique_runs(records[::-1]), runs)
            self.assertEqual(len(AuditHistoryRepository(root).list_records()), 2)

    def test_conflicting_reports_are_not_hidden_by_a_legacy_export(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.write_report(root, "first.json", make_report())
            self.write_report(root, "legacy.json", make_report(schema="1.0"))
            first, legacy = AuditHistoryRepository(root).list_records()
            for field, value in (
                ("desired_sha256", "b" * 64),
                ("actual_sha256", "b" * 64),
                ("evidence_source", "second.txt"),
                ("evidence_raw_sha256", "d" * 64),
                ("evidence_size_bytes", 123),
                ("compliance_score_percent", 98),
            ):
                with self.subTest(field=field):
                    other = replace(first, **{field: value})
                    with self.assertRaises(AuditRunConflict):
                        unique_runs([first, legacy, other])

    def test_repeated_measurements_are_distinct_even_with_matching_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.write_report(root, "a.json", make_report(run_id="A"))
            self.write_report(root, "b.json", make_report(run_id="B"))
            self.write_report(root, "c.json", make_report(run_id="B", device="R2"))
            records = AuditHistoryRepository(root).list_records()
            self.assertEqual(len(unique_runs(records)), 3)

    def test_resolved_runs_sorted_by_selected_report_timestamp(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.write_report(root, "a.json", make_report(run_id="A"))
            self.write_report(root, "a-copy.json", make_report(run_id="A"))
            self.write_report(root, "b.json", make_report(
                run_id="B", generated_at="2026-12-01T00:00:00Z"
            ))
            self.write_report(root, "a-legacy.json", make_report(
                run_id="A", schema="1.0", generated_at="2026-12-02T00:00:00Z"
            ))
            records = AuditHistoryRepository(root).list_records()
            self.assertEqual([r.run_id for r in unique_runs(records)], ["B", "A"])
            self.assertEqual(unique_runs(records), unique_runs(records[::-1]))

    def test_duplicate_run_ids_are_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            self.write_report(
                root, "R1/report.json",
                make_report(run_id="RUN-001"),
            )
            self.write_report(
                root, "R2/report.json",
                make_report(run_id="RUN-001", device="R2"),
            )

            records = AuditHistoryRepository(root).list_records()

            self.assertEqual(len(records), 2)
            self.assertEqual(
                {record.run_id for record in records},
                {"RUN-001"},
            )
            self.assertEqual(
                {record.device for record in records},
                {"R1", "R2"},
            )

    def test_records_are_sorted_newest_first(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            self.write_report(
                root, "old/report.json",
                make_report(
                    generated_at="2026-11-26T06:00:00+00:00"
                ),
            )
            self.write_report(
                root, "new/report.json",
                make_report(
                    generated_at="2026-11-30T06:00:00+00:00"
                ),
            )

            records = AuditHistoryRepository(root).list_records()

            self.assertEqual(records[0].report_path, "new/report.json")
            self.assertEqual(records[1].report_path, "old/report.json")

    def test_device_and_status_filters(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            self.write_report(
                root, "a.json",
                make_report(device="R1"),
            )
            self.write_report(
                root, "b.json",
                make_report(device="R1", drift=True),
            )
            self.write_report(
                root, "c.json",
                make_report(device="R2"),
            )

            records = AuditHistoryRepository(root).list_records(
                device="R1",
                status="DRIFT",
            )

            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].device, "R1")
            self.assertEqual(records[0].status, "drift")
            self.assertEqual(records[0].added, 1)

    def test_missing_reports_directory_returns_empty(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "missing"

            records = AuditHistoryRepository(root).list_records()

            self.assertEqual(records, [])

    def test_non_audit_json_is_ignored(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            self.write_report(
                root,
                "audit/report.json",
                make_report(),
            )

            experiment = root / "experiments/forward_1.json"
            experiment.parent.mkdir(parents=True, exist_ok=True)
            experiment.write_text(
                json.dumps({"throughput_mbps": 100.0}),
                encoding="utf-8",
            )

            records = AuditHistoryRepository(root).list_records()

            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].report_path, "audit/report.json")

    def test_invalid_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "broken.json"
            path.write_text("{invalid", encoding="utf-8")

            with self.assertRaises(AuditHistoryError):
                AuditHistoryRepository(root).list_records()

    def test_unsupported_schema_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            report = make_report()
            report["schema_version"] = "9.9"

            self.write_report(root, "report.json", report)

            with self.assertRaises(AuditHistoryError):
                AuditHistoryRepository(root).list_records()

    def test_inconsistent_change_counts_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            report = make_report(drift=True)
            report["result"]["change_counts"]["added"] = 2

            self.write_report(root, "report.json", report)

            with self.assertRaises(AuditHistoryError):
                AuditHistoryRepository(root).list_records()


if __name__ == "__main__":
    unittest.main()
