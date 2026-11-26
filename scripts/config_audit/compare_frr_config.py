#!/usr/bin/env python3

import argparse
import difflib
import hashlib
import sys
from pathlib import Path


def normalize_config(content: str, evidence: bool = False) -> list[str]:
    lines = content.splitlines()

    if evidence:
        marker = "Current configuration:"
        try:
            marker_index = lines.index(marker)
        except ValueError:
            raise ValueError(
                "Evidence does not contain Current configuration marker"
            )

        lines = lines[marker_index + 1:]

    normalized = []

    for raw_line in lines:
        line = raw_line.strip()

        if not line:
            continue

        if line in {"!", "end"}:
            continue

        if line.startswith("frr version "):
            continue

        normalized.append(line)

    return normalized


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="NetConfig Auditor FRR Configuration Comparator"
    )

    parser.add_argument("--desired", required=True, type=Path)
    parser.add_argument("--actual-evidence", required=True, type=Path)

    args = parser.parse_args()

    if not args.desired.is_file():
        print("[ERROR] Desired configuration not found")
        return 2

    if not args.actual_evidence.is_file():
        print("[ERROR] Actual evidence not found")
        return 2

    desired = normalize_config(
        args.desired.read_text(encoding="utf-8")
    )

    actual = normalize_config(
        args.actual_evidence.read_text(encoding="utf-8"),
        evidence=True,
    )

    print("========== CONFIGURATION AUDIT ==========")
    print(f"Desired SHA256: {sha256_file(args.desired)}")
    print(f"Actual SHA256:  {sha256_file(args.actual_evidence)}")

    if desired == actual:
        print("[COMPLIANT] Actual configuration matches desired state.")
        return 0

    print("[DRIFT DETECTED] Configuration mismatch.")

    diff = difflib.unified_diff(
        desired,
        actual,
        fromfile="desired",
        tofile="actual",
        lineterm="",
    )

    print("\n".join(diff))
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        print(f"[ERROR] {exc}")
        sys.exit(2)
