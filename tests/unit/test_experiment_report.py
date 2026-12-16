"""Check the published measurements without Docker or private lab captures."""

import csv
from itertools import product
from pathlib import Path
import unittest

from scripts.network.experiment_export import DIRECTIONS, SCENARIOS, summary


REPORT = Path(__file__).resolve().parents[2] / "reports/experiments/three-scenarios/20261215"


def read_rows(name):
    with (REPORT / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


class PublishedExperimentTest(unittest.TestCase):
    def test_complete_traffic_matrix_and_loss_rates(self):
        rows = read_rows("traffic.csv")
        self.assertCountEqual(
            [(int(r["trial"]), r["scenario"], r["direction"]) for r in rows],
            product(range(1, 6), SCENARIOS, DIRECTIONS),
        )
        for row in rows:
            with self.subTest(trial=row["trial"], scenario=row["scenario"], direction=row["direction"]):
                sent = int(row["udp_packets"])
                lost = int(row["udp_lost"])
                self.assertTrue(0 <= lost <= sent and sent > 0)
                self.assertAlmostEqual(100 * lost / sent, float(row["udp_loss_pct"]), delta=1e-6)
                self.assertEqual(int(row["ping_sent"]), 42)
                missed = 42 - int(row["ping_replies"])
                self.assertTrue(0 <= missed <= 42)
                self.assertAlmostEqual(100 * missed / 42, float(row["ping_loss_pct"]), delta=1e-6)

    def test_recovery_requires_both_directions(self):
        rows = read_rows("recovery.csv")
        self.assertCountEqual([int(r["trial"]) for r in rows], range(1, 6))
        self.assertEqual(len({r["run_id"] for r in rows}), 5)
        for row in rows:
            times = [float(row[k]) for k in ("forward_s", "reverse_s")]
            self.assertLessEqual(0, float(row["detection_s"]))
            self.assertLess(float(row["detection_s"]), min(times))
            self.assertEqual(max(times), float(row["recovery_s"]))
            self.assertEqual(float(row["after_pct"]), 100)

    def test_summary_reproduces_from_published_rows(self):
        def numeric(name):
            labels = {"direction", "scenario", "run_id"}
            return [{k: v if k in labels or not v else float(v) for k, v in row.items()}
                    for row in read_rows(name)]

        def key(row):
            return row["scenario"], row["direction"], row["metric"]

        expected = summary(numeric("traffic.csv"), numeric("recovery.csv"))
        published = read_rows("summary.csv")
        self.assertCountEqual(map(key, published), map(key, expected))
        actual = {key(row): row for row in published}
        for row in expected:
            with self.subTest(series=key(row)):
                saved = actual[key(row)]
                self.assertEqual(int(saved["n"]), 5)
                # Raw observations and aggregates were rounded independently.
                for field in ("mean", "sample_sd", "minimum", "maximum"):
                    self.assertAlmostEqual(row[field], float(saved[field]), delta=2e-6)
