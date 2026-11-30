"""Command-line interface for NetConfig Auditor."""

import argparse
import sys
from pathlib import Path

from scripts.config_audit.compliance import evaluate_compliance
from scripts.config_audit.evidence_loader import (
    EvidenceLoadError,
    load_desired_configuration,
    load_running_evidence,
)
from scripts.config_audit.report_generator import (
    build_audit_report,
    write_audit_report,
)


def _add_input_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--desired",
        required=True,
        help="Path to desired FRR configuration.",
    )
    parser.add_argument(
        "--evidence",
        required=True,
        help="Path to actual running-configuration evidence.",
    )


def _load_inputs(args):
    desired = load_desired_configuration(args.desired)
    actual = load_running_evidence(args.evidence)
    return desired, actual


def _validate_run_id(run_id: str) -> str:
    if (
        not run_id
        or run_id in {".", ".."}
        or Path(run_id).name != run_id
        or "/" in run_id
        or "\\" in run_id
    ):
        raise ValueError("run_id must be a single safe filename component.")

    return run_id


def _run_validate(args) -> int:
    desired, actual = _load_inputs(args)

    from scripts.config_audit.canonical_hash import canonical_sha256

    print("========== CONFIGURATION VALIDATION ==========")
    print("[VALID] Desired configuration")
    print("Source:", desired.source_path)
    print("Entries:", len(desired.normalized.entries))
    print("Raw SHA256:", desired.raw_sha256)
    print("Canonical SHA256:", canonical_sha256(desired.normalized))

    print()
    print("[VALID] Actual running evidence")
    print("Source:", actual.source_path)
    print("Entries:", len(actual.normalized.entries))
    print("Size:", actual.size_bytes, "bytes")
    print("Raw SHA256:", actual.raw_sha256)
    print("Canonical SHA256:", canonical_sha256(actual.normalized))

    print()
    print("[PASS] Both input files are valid.")

    return 0


def _run_audit(args) -> int:
    desired, actual = _load_inputs(args)

    compliance = evaluate_compliance(
        desired.normalized,
        actual.normalized,
    )

    run_id = _validate_run_id(
        args.run_id or Path(args.evidence).parent.name
    )

    report = build_audit_report(
        compliance,
        run_id=run_id,
        device=args.device,
        evidence_source=actual.source_path,
        evidence_raw_sha256=actual.raw_sha256,
        evidence_size_bytes=actual.size_bytes,
    )

    output_dir = Path(args.output)
    output_path = output_dir / f"{run_id}.json"

    output_dir.mkdir(parents=True, exist_ok=True)

    # Exclusive creation: existing reports are never overwritten.
    write_audit_report(report, output_path)

    print("========== NETCONFIG AUDITOR ==========")
    print("Device:", args.device)
    print("Run ID:", run_id)
    print("Status:", compliance.status.value.upper())
    print(f"Compliance: {compliance.score:.2f}%")
    print("Total changes:", compliance.total_changes)
    print("Added:", compliance.added)
    print("Removed:", compliance.removed)
    print("Modified:", compliance.modified)
    print("Evidence:", actual.source_path)
    print("Raw SHA256:", actual.raw_sha256)
    print("Report:", output_path)

    if compliance.is_compliant:
        print("\n[COMPLIANT] Configuration matches desired state.")
        return 0

    print("\n[DRIFT DETECTED] Configuration differs from desired state.")
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="netconfig-auditor",
        description="NetConfig Auditor configuration auditing CLI.",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    audit_parser = subparsers.add_parser(
        "audit",
        help="Audit actual configuration against desired state.",
    )
    _add_input_arguments(audit_parser)
    audit_parser.add_argument(
        "--device",
        required=True,
        help="Network device identifier.",
    )
    audit_parser.add_argument(
        "--output",
        required=True,
        help="Directory for JSON audit reports.",
    )
    audit_parser.add_argument(
        "--run-id",
        help="Optional report ID. Defaults to evidence parent directory.",
    )
    audit_parser.set_defaults(handler=_run_audit)

    validate_parser = subparsers.add_parser(
        "validate",
        help="Validate desired configuration and actual evidence.",
    )
    _add_input_arguments(validate_parser)
    validate_parser.set_defaults(handler=_run_validate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return args.handler(args)
    except (EvidenceLoadError, OSError, ValueError, TypeError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
