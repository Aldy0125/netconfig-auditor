"""Validate an experiment and derive CSV measurements from the raw captures."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean, stdev

from scripts.network.experiment_metrics import outage, ping_result, receiver

SCENARIOS = ("normal", "high", "fault")
DIRECTIONS = ("forward", "reverse")


def load(path):
    return json.loads(path.read_bytes())


def measurements(root):
    rows, failures = [], []
    for trial in range(1, 6):
        for scenario in SCENARIOS:
            folder = root / f"{trial}-{scenario}"
            result = load(folder / "result.json")
            if (result["scenario"], result["trial"]) != (scenario, trial):
                raise ValueError("Unexpected trial identity")
            timings = {}
            for direction in DIRECTIONS:
                directory = folder / direction
                row = {"trial": trial, "scenario": scenario, "direction": direction}
                row.update(ping_result((directory / "rtt.log").read_text(), 42))
                for kind in ["tcp", "udp"]:
                    values = receiver(load(directory / f"{kind}.json"), kind == "udp")
                    for k, v in values.items():
                        if result["directions"][direction][kind][k] != v:
                            raise ValueError("Original iPerf result mismatch")
                    row.update({f"{kind}_{key}": value for key, value in values.items()})
                row.update(cpu_busy_pct=result["cpu_busy_pct"], bg_sent_mbps="", bg_received_mbps="")
                if scenario == "high":
                    load_report = load(directory / "background.json")
                    row["bg_sent_mbps"] = load_report["end"]["sum_sent"]["bits_per_second"] / 1e6
                    row["bg_received_mbps"] = receiver(load_report, True)["mbps"]
                if scenario == "fault":
                    timings[direction] = outage((directory / "outage.log").read_text(),
                                                 load(folder / "event.json")["start"])
                rows.append(row)
            if scenario == "fault":
                with (folder / "audit.csv").open() as source:
                    audit = {r["device"]: r for r in csv.DictReader(source)}
                if (set(audit) != {"R1", "R2", "R3"} or
                        any(x["after_percent"] != "100.0" for x in audit.values()) or
                        {k for k, x in audit.items() if x["attempted"] == "True"} != {"R2"} or
                        audit["R2"]["vtysh_rc"] != "0"):
                    raise ValueError("Invalid recovery audit")
                detected = min(t[0] for t in timings.values())
                recovery = max(t[1] for t in timings.values())
                if recovery != result["recovered_s"] or detected != result["detected_s"]:
                    raise ValueError("Original recovery result mismatch")
                failures.append(dict(trial=trial, run_id=audit["R2"]["run_id"],
                                     detection_s=detected, recovery_s=recovery,
                                     forward_s=timings["forward"][1], reverse_s=timings["reverse"][1],
                                     ansible_s=result["ansible_s"], before_pct=audit["R2"]["before_percent"],
                                     after_pct=audit["R2"]["after_percent"]))
    return rows, failures


def describe(values):
    if len(values) != 5:
        raise ValueError("Require exactly five observations")
    return dict(n=len(values), mean=mean(values), sample_sd=stdev(values), minimum=min(values), maximum=max(values))


def summary(rows, failures):
    output = []
    for scenario in SCENARIOS:
        for direction in DIRECTIONS:
            subset = [row for row in rows if row["scenario"] == scenario and row["direction"] == direction]
            for metric in ("rtt_ms", "ping_loss_pct", "tcp_mbps", "udp_mbps", "udp_jitter_ms",
                           "udp_loss_pct", "bg_sent_mbps", "bg_received_mbps"):
                if metric.startswith("bg_") and scenario != "high":
                    continue
                output.append(dict(scenario=scenario, direction=direction, metric=metric,
                                   **describe([r[metric] for r in subset])))
    for metric in ("detection_s", "recovery_s", "ansible_s"):
        output.append(dict(scenario="fault", direction="both", metric=metric,
                           **describe([r[metric] for r in failures])))
    return output


def export(root, dest):
    rows, failures = measurements(root)
    tables = {"traffic": rows, "recovery": failures, "summary": summary(rows, failures)}
    dest.mkdir(parents=True, exist_ok=True)
    for name, entries in tables.items():
        with (dest / f"{name}.csv").open("x", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(entries[0]), lineterminator="\n")
            writer.writeheader()
            for row in entries:
                writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    export(args.root, args.dest)
