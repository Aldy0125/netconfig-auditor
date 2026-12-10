import hashlib
import json
import math
import statistics

from pathlib import Path


EXPERIMENT_ROOT = (
    Path(__file__).resolve().parents[2]
    / "reports"
    / "experiments"
    / "normal-operation"
    / "20261209"
)

DIRECTIONS = ("forward", "reverse")
REPETITIONS = 5


class ExperimentDataError(ValueError):
    pass


def _number(value, name, minimum=0, maximum=None):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < minimum
        or (maximum is not None and value > maximum)
    ):
        raise ExperimentDataError(f"Invalid {name}.")

    return float(value)


def _integer(value, name):
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value < 0
    ):
        raise ExperimentDataError(f"Invalid {name}.")

    return value


def _summarize(values):
    if len(values) != REPETITIONS:
        raise ExperimentDataError("Invalid repetition count.")

    return {
        "mean": round(statistics.mean(values), 6),
        "stddev": round(statistics.stdev(values), 6),
        "min": round(min(values), 6),
        "max": round(max(values), 6),
    }


def _verify_manifest(root):
    manifest = root / "SHA256SUMS"

    if manifest.is_symlink() or not manifest.is_file():
        raise ExperimentDataError("Experiment manifest unavailable.")

    expected = {}

    try:
        lines = manifest.read_text(encoding="utf-8").splitlines()

        for line in lines:
            digest, separator, name = line.partition("  ")

            if (
                not separator
                or len(digest) != 64
                or any(c not in "0123456789abcdef" for c in digest)
            ):
                raise ExperimentDataError("Invalid checksum manifest.")

            if name.startswith("./"):
                name = name[2:]

            path = Path(name)

            if (
                path.is_absolute()
                or ".." in path.parts
                or name in expected
            ):
                raise ExperimentDataError("Invalid manifest path.")

            expected[name] = digest

    except (OSError, UnicodeError) as exc:
        raise ExperimentDataError("Unable to read manifest.") from exc

    required = {
        f"{direction}_{run}.json"
        for direction in DIRECTIONS
        for run in range(1, REPETITIONS + 1)
    }

    required |= {
        f"udp/{direction}_{run}.json"
        for direction in DIRECTIONS
        for run in range(1, REPETITIONS + 1)
    }

    if set(expected) != required:
        raise ExperimentDataError("Unexpected experiment evidence set.")

    for name, digest in expected.items():
        path = root / name

        if path.is_symlink() or not path.is_file():
            raise ExperimentDataError("Experiment evidence unavailable.")

        try:
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as exc:
            raise ExperimentDataError("Unable to read experiment evidence.") from exc

        if actual != digest:
            raise ExperimentDataError("Experiment evidence integrity failed.")


def _load_run(root, protocol, direction, run):
    relative = (
        f"{direction}_{run}.json"
        if protocol == "TCP"
        else f"udp/{direction}_{run}.json"
    )

    try:
        data = json.loads(
            (root / relative).read_text(encoding="utf-8")
        )

        start = data["start"]["test_start"]
        end = data["end"]

        if start["protocol"] != protocol:
            raise ExperimentDataError("Experiment protocol mismatch.")

        received = end["sum_received"]

        result = {
            "throughput_mbps": (
                _number(
                    received["bits_per_second"],
                    "received throughput",
                ) / 1_000_000
            )
        }

        if protocol == "TCP":
            sent = end["sum_sent"]
            result["retransmissions"] = _integer(
                sent["retransmits"],
                "TCP retransmissions",
            )

        else:
            result["jitter_ms"] = _number(
                received["jitter_ms"],
                "UDP jitter",
            )

            result["packet_loss_percent"] = _number(
                received["lost_percent"],
                "UDP packet loss",
                maximum=100,
            )

            result["lost_packets"] = _integer(
                received["lost_packets"],
                "UDP lost packets",
            )

            result["received_packets"] = _integer(
                received["packets"],
                "UDP packet count",
            )

            if result["lost_packets"] > result["received_packets"]:
                raise ExperimentDataError("Invalid UDP packet counts.")

    except ExperimentDataError:
        raise
    except (
        OSError,
        UnicodeError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
    ) as exc:
        raise ExperimentDataError(
            "Experiment evidence is invalid."
        ) from exc

    return result


def load_public_experiment(root=None):
    root = Path(root) if root is not None else EXPERIMENT_ROOT

    if root.is_symlink() or not root.is_dir():
        raise ExperimentDataError("Experiment data unavailable.")

    _verify_manifest(root)

    output = {
        "experiment": "normal-operation",
        "date": "2026-12-09",
        "environment": "Virtualized Containerlab network on WSL2",
        "topology": "H1-R1-R2-R3-H2",
        "duration_seconds": 10,
        "repetitions_per_direction": REPETITIONS,
        "protocols": {},
    }

    for protocol in ("TCP", "UDP"):
        result = {}

        for direction in DIRECTIONS:
            runs = [
                _load_run(root, protocol, direction, run)
                for run in range(1, REPETITIONS + 1)
            ]

            direction_result = {
                "throughput_mbps": _summarize([
                    item["throughput_mbps"] for item in runs
                ])
            }

            if protocol == "TCP":
                direction_result["retransmissions_total"] = sum(
                    item["retransmissions"] for item in runs
                )
            else:
                direction_result["jitter_ms"] = _summarize([
                    item["jitter_ms"] for item in runs
                ])

                direction_result["packet_loss_percent"] = _summarize([
                    item["packet_loss_percent"] for item in runs
                ])

                direction_result["lost_packets_total"] = sum(
                    item["lost_packets"] for item in runs
                )

                direction_result["reported_packets_total"] = sum(
                    item["received_packets"] for item in runs
                )

            result[direction] = direction_result

        output["protocols"][protocol.lower()] = result

    return output
