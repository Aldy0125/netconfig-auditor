"""Read-only preflight and evidence collection for the three-node playbook."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from scripts.config_audit.compliance import evaluate_compliance
from scripts.config_audit.normalizer import normalize_frr_config
from scripts.config_audit.report_generator import build_audit_report, write_audit_report


DEVICES = ("R1", "R2", "R3")
PREFIXES = {"live": "clab-nca-three-node-", "sandbox": "nca-s3-check-"}
IMAGE = "quay.io/frrouting/frr:containerlab-10.7.1"
LAN = {"R1": "eth1", "R2": None, "R3": "eth2"}
RUN_ID = re.compile(r"[0-9]{8}T[0-9]{12}Z")


def docker(*args, stdin=None):
    return subprocess.run(
        ["docker", *args], input=stdin, text=True, capture_output=True,
        timeout=20, check=True,
    ).stdout


def identify(lab, device):
    """Pin subsequent commands to the verified container, even if renamed."""
    name = PREFIXES[lab] + device
    fmt = (
        '{{.Id}} {{.State.Running}} {{.Config.Hostname}} {{.Config.Image}} '
        '{{index .Config.Labels "clab-node-name"}} '
        '{{.HostConfig.NetworkMode}} '
        + ('{{index .Config.Labels "nca.sandbox"}}' if lab == "sandbox"
           else '{{index .Config.Labels "containerlab"}}')
    )
    fields = docker("inspect", "--type", "container", "--format", fmt, name).split()
    expected = ["clab", "nca-three-node"] if lab == "live" else ["none", "stage3"]
    if (len(fields) != 7 or not re.fullmatch(r"[0-9a-f]{64}", fields[0])
            or fields[1:] != ["true", device, IMAGE, device, *expected]):
        raise ValueError(f"Unexpected container identity or state for {name}")
    return fields[0]


def validate_target(device, candidate):
    """Check the lab structure before FRR checks the syntax of individual commands."""
    patterns = [
        "frr defaults traditional", f"hostname {device}", "domainname localdomain",
        "log stdout", "service integrated-vtysh-config",
    ]
    for interface in ("eth1", "eth2", "lo"):
        passive = interface == "lo" or interface == LAN[device]
        patterns.append(f"interface {interface}")
        if interface != "lo":
            patterns.append(r" description [A-Za-z0-9_-]+")
        patterns.extend([
            r" ip address [0-9.]+/[0-9]+", r" ip ospf area 0\.0\.0\.0",
            " ip ospf passive" if passive else " ip ospf network point-to-point",
        ])
    patterns.extend(["router ospf", r" ospf router-id [0-9.]+"])
    lines = [line.rstrip() for line in candidate.splitlines() if line.strip() not in ("", "!")]
    if len(lines) != len(patterns) or any(
        not re.fullmatch(pattern, line) for pattern, line in zip(patterns, lines)
    ):
        raise ValueError(f"Wrong device, incomplete or unsupported target for {device}")
    return normalize_frr_config(candidate)


def read_runtime(container, device, candidate=None):
    """Capture evidence from the pinned FRR container, without changing it."""
    def show(command):
        return docker("exec", container, "vtysh", "-c", "show " + command)

    if not {"zebra", "ospfd"} <= set(show("daemons").split()):
        raise ValueError("FRR requires zebra and ospfd")
    if candidate is not None:
        docker("exec", "-i", container, "vtysh", "-C", "-f", "/dev/stdin", stdin=candidate)
    version = show("version")
    running = show("running-config")
    if (not version.startswith("FRRouting ") or not running.rstrip().endswith("\nend")
            or "Current configuration:" not in running.splitlines()
            or f"hostname {device}" not in running.splitlines()):
        raise ValueError("Incomplete or mismatched FRR evidence")
    return version, running


def restorable(target, actual):
    """Allow missing lines and changed descriptions in their original contexts."""
    def key(entry):
        if entry.path and entry.command.startswith("description "):
            return (entry.path, "description")
        return entry

    remaining = (key(entry) for entry in target.entries)
    return all(key(entry) in remaining for entry in actual.entries)


def inspect_node(lab, device, run_id, phase, candidate, expected_id=None):
    if not RUN_ID.fullmatch(run_id):
        raise ValueError("Invalid UTC run ID")
    target = validate_target(device, candidate)
    container = identify(lab, device)
    if phase == "after" and container != expected_id:
        raise ValueError("Container changed during configuration")
    version, running = read_runtime(container, device, candidate)
    actual = normalize_frr_config(running, evidence=True)
    result = evaluate_compliance(target, actual)
    # vtysh -f merges configuration. Never assume it will delete extra lines.
    remaining = iter(target.entries)
    can_merge = len(actual.entries) < len(target.entries) and all(
        entry in remaining for entry in actual.entries
    )
    if phase != "preview":
        folder = Path("data/raw/three-node") / lab / run_id / device / phase
        folder.mkdir(parents=True, exist_ok=False)
        evidence = folder / "running-config.txt"
        data = running.encode("utf-8")
        evidence.write_bytes(data)
        (folder / "version.txt").write_text(version, encoding="utf-8")
        report = build_audit_report(
            result, device=device, run_id=run_id, evidence_source=evidence.as_posix(),
            evidence_raw_sha256=sha256(data).hexdigest(), evidence_size_bytes=len(data),
        )
        if lab == "live" and phase in ("audit", "after"):
            output = Path("reports/three-node") / device
            output.mkdir(parents=True, exist_ok=True)
        else:
            output = folder
        write_audit_report(report, output / f"{run_id}.json")

    return {
        "device": device, "container": container, "compliant": result.is_compliant,
        "can_merge": can_merge, "score": result.score,
        "can_restore": lab == "sandbox" and restorable(target, actual),
        "matches": result.exact_matches, "entries": result.desired_entries,
        "changes": result.total_changes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", choices=PREFIXES)
    parser.add_argument("device", choices=DEVICES)
    parser.add_argument("run_id")
    parser.add_argument("phase", choices=["preview", "audit", "before", "after"])
    parser.add_argument("expected_id", nargs="?")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        print(json.dumps(inspect_node(**vars(args), candidate=sys.stdin.read())))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"{args.device} {args.phase} failed: {exc}\n")


if __name__ == "__main__":
    main()
