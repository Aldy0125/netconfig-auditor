"""Command-line interface for NetConfig Auditor."""

import argparse
import sys
import tempfile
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

from scripts.config_audit.history import (
    AuditHistoryError,
    AuditHistoryRepository,
    unique_runs,
)

from scripts.config_audit.backup import BackupRepository
from scripts.config_audit.restore import BackupRestorer
from scripts.config_audit.remediation import (
    RemediationPlanStatus,
    build_remediation_plan,
)
from scripts.config_audit.remediation_policy import RemediationPolicy
from scripts.config_audit.remediation_report import (
    build_remediation_report,
    write_remediation_report,
)

from scripts.config_audit.remediation_approval import (
    create_approval,
    load_approval,
    verify_approval,
    write_approval,
)

from scripts.config_audit.remediation_adapter import MockFRRAdapter
from scripts.config_audit.remediation_executor import (
    ExecutionStatus,
    RemediationExecutor,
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


def _run_history_list(args) -> int:
    repository = AuditHistoryRepository(args.reports_root)

    records = repository.list_records(device=args.device)
    if not args.all_versions:
        records = unique_runs(records)
    if args.status:
        records = [r for r in records if r.status == args.status]

    print("========== AUDIT HISTORY ==========")
    print("Reports root:", repository.reports_root)
    print("Total records:", len(records))
    print("Distinct evidence paths:", len({r.evidence_source for r in records}))

    if not records:
        print("[INFO] No audit reports found.")
        return 0

    print()
    print(
        "TIMESTAMP | DEVICE | STATUS | COMPLIANCE | "
        "CHANGES | RUN ID | REPORT"
    )

    for record in records:
        print(
            f"{record.generated_at.isoformat(timespec='seconds')} | "
            f"{record.device} | "
            f"{record.status.upper()} | "
            f"{record.compliance_score_percent:.2f}% | "
            f"{record.total_changes} | "
            f"{record.run_id} | "
            f"{record.report_path}"
        )

    return 0


def _run_history_show(args) -> int:
    repository = AuditHistoryRepository(args.reports_root)

    report_root = repository.reports_root
    report_path = Path(args.report).expanduser()

    if not report_path.is_absolute():
        report_path = Path.cwd() / report_path

    report_path = report_path.resolve()

    try:
        relative_path = report_path.relative_to(report_root)
    except ValueError as exc:
        raise ValueError(
            "Report path must be inside the reports root."
        ) from exc

    if not report_path.is_file():
        raise AuditHistoryError(
            f"Audit report does not exist: {report_path}"
        )

    records = repository.list_records()

    record = next(
        (
            item for item in records
            if item.report_path == relative_path.as_posix()
        ),
        None,
    )

    if record is None:
        raise AuditHistoryError(
            "Audit report was not found in history."
        )

    print("========== AUDIT HISTORY DETAIL ==========")
    print("Report:", record.report_path)
    print("Schema version:", record.schema_version)
    print("Run ID:", record.run_id)
    print("Device:", record.device)
    print("Generated at:", record.generated_at.isoformat())
    print("Evidence source:", record.evidence_source)

    print()
    print("========== AUDIT RESULT ==========")
    print("Status:", record.status.upper())
    print(f"Compliance: {record.compliance_score_percent:.2f}%")
    print("Desired entries:", record.desired_entries)
    print("Actual entries:", record.actual_entries)
    print("Exact matches:", record.exact_matches)
    print("Total changes:", record.total_changes)
    print("Added:", record.added)
    print("Removed:", record.removed)
    print("Modified:", record.modified)

    print()
    print("========== CONFIGURATION HASHES ==========")
    print("Desired SHA256:", record.desired_sha256)
    print("Actual SHA256:", record.actual_sha256)

    print()
    print("========== EVIDENCE INTEGRITY ==========")
    print("Raw SHA256:", record.evidence_raw_sha256 or "N/A")
    print("Size:", record.evidence_size_bytes or "N/A")

    print()
    print("========== CONFIGURATION CHANGES ==========")

    if not record.changes:
        print("No configuration changes.")
    else:
        for index, change in enumerate(record.changes, start=1):
            context = " > ".join(change.path) or "(global)"

            print(
                f"{index}. [{change.change_type.upper()}] "
                f"{context}: {change.command}"
            )
            print("   Line:", change.line_number)

            if change.previous_command:
                print(
                    "   Previous command:",
                    change.previous_command,
                )

    return 0


def _run_backup_create(args) -> int:
    repository = BackupRepository(args.backups_root)

    record = repository.create_backup(
        source_dir=args.source_dir,
        device=args.device,
        backup_id=args.backup_id,
        runtime_dir=args.runtime_dir,
    )

    print("========== BACKUP CREATED ==========")
    print("Backup ID:", record.backup_id)
    print("Device:", record.device)
    print("Created at:", record.created_at)
    print("Backup path:", record.backup_path)
    print("Files:", len(record.files))

    for item in record.files:
        print(
            f"{item.path} | {item.size_bytes} bytes "
            f"| SHA256: {item.sha256}"
        )

    print("\n[PASS] Backup created successfully.")
    return 0


def _run_backup_verify(args) -> int:
    repository = BackupRepository(args.backups_root)

    backup_path = Path(args.path).expanduser()

    if not backup_path.is_absolute():
        backup_path = Path.cwd() / backup_path

    if backup_path.is_symlink():
        raise ValueError("Backup path cannot be a symlink.")

    backup_path = backup_path.resolve()
    backup_root = repository.backups_root.resolve()

    try:
        backup_path.relative_to(backup_root)
    except ValueError as exc:
        raise ValueError(
            "Backup path must be inside the backups root."
        ) from exc

    result = repository.verify_backup(backup_path)

    print("========== BACKUP VERIFICATION ==========")
    print("Backup ID:", result.backup_id)
    print("Device:", result.device)
    print("Backup path:", result.backup_path)
    print("Verified files:", result.verified_files)
    print("Manifest SHA256:", result.manifest_sha256)
    print("\n[PASS] Backup integrity verified.")

    return 0


def _run_restore_sandbox(args) -> int:
    backup_root_arg = Path(args.backups_root).expanduser()

    if backup_root_arg.is_symlink():
        raise ValueError("Backup root cannot be a symlink.")

    backup_root = backup_root_arg.resolve(strict=True)

    if not backup_root.is_dir():
        raise ValueError("Backup root must be a directory.")

    backup_arg = Path(args.backup).expanduser()

    if backup_arg.is_symlink():
        raise ValueError("Backup path cannot be a symlink.")

    if not backup_arg.is_absolute():
        backup_arg = Path.cwd() / backup_arg

    backup_path = backup_arg.resolve(strict=True)

    try:
        backup_path.relative_to(backup_root)
    except ValueError as exc:
        raise ValueError(
            "Backup must be inside the configured backup root."
        ) from exc

    verification = BackupRepository(
        backup_root
    ).verify_backup(backup_path)

    sandbox_arg = Path(args.sandbox_root).expanduser()

    if not sandbox_arg.is_absolute():
        raise ValueError("Sandbox root must be an absolute path.")

    if sandbox_arg.is_symlink():
        raise ValueError("Sandbox root cannot be a symlink.")

    sandbox_root = sandbox_arg.resolve()
    temp_root = Path(tempfile.gettempdir()).resolve()

    try:
        sandbox_root.relative_to(temp_root)
    except ValueError as exc:
        raise ValueError(
            "Restoration sandbox must be inside the system temp directory."
        ) from exc

    if sandbox_root == temp_root:
        raise ValueError(
            "System temp directory itself cannot be the sandbox."
        )

    if sandbox_root.exists():
        if not sandbox_root.is_dir():
            raise ValueError("Sandbox root must be a directory.")

        if sandbox_root.stat().st_mode & 0o077:
            raise ValueError(
                "Existing sandbox root permissions must be private."
            )
    else:
        sandbox_root.mkdir(parents=True, mode=0o700)

    device_root = sandbox_root / verification.device

    if device_root.is_symlink():
        raise ValueError("Device sandbox cannot be a symlink.")

    if device_root.exists():
        if not device_root.is_dir():
            raise ValueError("Device sandbox must be a directory.")

        if device_root.stat().st_mode & 0o077:
            raise ValueError(
                "Existing device sandbox permissions must be private."
            )
    else:
        device_root.mkdir(mode=0o700)

    target = device_root / verification.backup_id

    result = BackupRestorer(
        backup_root
    ).restore_to_directory(
        backup_path,
        target,
    )

    print("========== SANDBOX RESTORATION ==========")
    print("Backup ID:", result.backup_id)
    print("Device:", result.device)
    print("Target:", result.target_dir)
    print("Restored files:", len(result.restored_files))

    for name in result.restored_files:
        print("[RESTORED]", name)

    print("\n[PASS] Sandbox restoration completed.")
    print("[INFO] No live router configuration was modified.")

    return 0


def _run_remediation_plan(args) -> int:
    desired = load_desired_configuration(args.desired)
    actual = load_running_evidence(args.evidence)

    policy = RemediationPolicy(
        allowed_add_commands=frozenset(args.allow_add),
        allowed_remove_commands=frozenset(args.allow_remove),
    )

    plan = build_remediation_plan(
        desired.normalized,
        actual.normalized,
        policy,
    )

    print("========== REMEDIATION PLAN ==========")
    print("Device:", args.device)
    print("Status:", plan.status.value.upper())
    print("Desired SHA256:", plan.desired_sha256)
    print("Actual SHA256:", plan.actual_sha256)
    print("Total actions:", plan.total_actions)
    print("Blocked actions:", plan.blocked_actions)
    print("Approval required:", "YES" if plan.requires_approval else "NO")
    print("Execution: DISABLED (planning only)")

    for index, action in enumerate(plan.actions, 1):
        print(f"\nAction {index}")
        print("Operation:", action.operation.value.upper())
        print("Context:", " / ".join(action.path) or "(global)")
        print("Change type:", action.change_type.value)

        if action.policy_decision.allowed:
            print("Command:", action.command)
            print("Policy: ALLOWED")
        else:
            print("Command: [HIDDEN - BLOCKED]")
            print("Policy: BLOCKED")

        print("Reason:", action.policy_decision.reason)

    if args.report and not args.run_id:
        raise ValueError(
            "--run-id is required when --report is specified."
        )

    if args.run_id and not args.report:
        raise ValueError(
            "--report is required when --run-id is specified."
        )

    if args.report:
        report = build_remediation_report(
            plan,
            run_id=args.run_id,
            device=args.device,
            desired_source=desired.source_path,
            actual_source=actual.source_path,
        )

        report_path = write_remediation_report(
            report,
            args.report,
        )

        print("Report:", report_path)

    if plan.is_compliant:
        print("\n[PASS] No remediation required.")
        return 0

    if plan.is_blocked:
        print("\n[BLOCKED] Review blocked remediation actions.")
        return 1

    print("\n[PASS] Remediation plan generated.")
    print("[INFO] Operator approval is required before any future execution.")

    return 0


def _build_approval_plan(args):
    run_id = _validate_run_id(args.run_id)
    desired, actual = _load_inputs(args)

    policy = RemediationPolicy(
        allowed_add_commands=frozenset(args.allow_add),
        allowed_remove_commands=frozenset(args.allow_remove),
    )

    plan = build_remediation_plan(
        desired.normalized,
        actual.normalized,
        policy,
    )

    return desired, actual, plan, run_id


def _run_approval_create(args) -> int:
    _, _, plan, run_id = _build_approval_plan(args)

    print("========== APPROVAL CREATION ==========")
    print("Device:", args.device)
    print("Run ID:", run_id)
    print("Plan status:", plan.status.value.upper())
    print("Desired SHA256:", plan.desired_sha256)
    print("Actual SHA256:", plan.actual_sha256)
    print("Total actions:", plan.total_actions)
    print("Blocked actions:", plan.blocked_actions)

    if plan.status != RemediationPlanStatus.READY:
        print("\n[REJECTED] Only READY plans can receive approval.")
        return 1

    if not plan.requires_approval:
        print("\n[REJECTED] Explicit approval is not required by this plan.")
        return 1

    approval = create_approval(
        plan,
        device=args.device,
        run_id=run_id,
        approved_by=args.approved_by,
        ttl_minutes=args.ttl_minutes,
    )

    output_path = write_approval(
        approval,
        args.output,
    )

    print("\n[PASS] Approval record created.")
    print("Approved by:", approval.approved_by)
    print("Approved at:", approval.approved_at)
    print("Expires at:", approval.expires_at)
    print("Plan SHA256:", approval.plan_sha256)
    print("Approval file:", output_path)
    print("[INFO] No network configuration was executed.")

    return 0


def _run_approval_inspect(args) -> int:
    approval = load_approval(args.approval)

    print("========== APPROVAL INSPECTION ==========")
    print("Record validation: PASS")
    print("Schema version:", approval.schema_version)
    print("Device:", approval.device)
    print("Run ID:", approval.run_id)
    print("Approved by:", approval.approved_by)
    print("Approved at:", approval.approved_at)
    print("Expires at:", approval.expires_at)
    print("Plan SHA256:", approval.plan_sha256)
    print("Desired SHA256:", approval.desired_sha256)
    print("Actual SHA256:", approval.actual_sha256)
    print("Approval file:", Path(args.approval))
    print()
    print("[INFO] Current plan verification has not been performed.")
    print("[INFO] Record validation does not prove operator identity.")

    return 0


def _run_approval_verify(args) -> int:
    approval = load_approval(args.approval)
    _, _, plan, run_id = _build_approval_plan(args)

    print("========== APPROVAL VERIFICATION ==========")
    print("Device:", args.device)
    print("Run ID:", run_id)
    print("Current plan status:", plan.status.value.upper())

    if plan.status != RemediationPlanStatus.READY:
        print("\n[REJECTED] Current plan is not READY.")
        return 1

    if not plan.requires_approval:
        print("\n[REJECTED] Current plan does not require approval.")
        return 1

    verify_approval(
        approval,
        plan,
        device=args.device,
        run_id=run_id,
    )

    print("Plan SHA256:", approval.plan_sha256)
    print("Desired SHA256:", approval.desired_sha256)
    print("Actual SHA256:", approval.actual_sha256)
    print("Approved by:", approval.approved_by)
    print("Expires at:", approval.expires_at)
    print("\n[PASS] Approval matches the current remediation plan.")
    print("[INFO] Verification only. No network configuration was executed.")

    return 0


def _run_remediation_execute(args) -> int:
    desired, actual, plan, run_id = _build_approval_plan(args)

    print("========== REMEDIATION EXECUTION ==========")
    print("Device:", args.device)
    print("Run ID:", run_id)
    print("Plan status:", plan.status.value.upper())

    if plan.status != RemediationPlanStatus.READY:
        print("\n[REJECTED] Only READY remediation plans can be executed.")
        return 1

    if not plan.requires_approval:
        print("\n[REJECTED] Explicit approval is required.")
        return 1

    approval = load_approval(args.approval)

    policy = RemediationPolicy(
        allowed_add_commands=frozenset(args.allow_add),
        allowed_remove_commands=frozenset(args.allow_remove),
    )

    running_config = Path(actual.source_path).read_text(
        encoding="utf-8"
    )

    adapter = MockFRRAdapter(
        args.device,
        running_config,
    )

    backup_repository = BackupRepository(args.backup_root)

    executor = RemediationExecutor(
        adapter,
        backup_repository,
        report_directory=args.report_dir,
    )

    result = executor.execute(
        plan,
        desired.normalized,
        policy,
        approval,
        device=args.device,
        run_id=run_id,
    )

    print("Status:", result.status.value.upper())
    print("Applied actions:", result.applied_actions)

    if result.backup_id is not None:
        print("Backup ID:", result.backup_id)
        print("Backup path:", result.backup_path)

    if result.final_sha256 is not None:
        print("Final SHA256:", result.final_sha256)

    if result.execution_id is not None:
        print("Execution ID:", result.execution_id)

    if result.report_path is not None:
        print("Execution report:", result.report_path)

    if result.status == ExecutionStatus.SUCCESS:
        if result.report_error is not None:
            print(
                "\n[WARNING] Remediation succeeded, "
                "but execution report could not be saved."
            )
            return 1

        print(
            "\n[PASS] Remediation completed and compliance verified."
        )
        return 0

    if result.report_error is not None:
        print("[WARNING] Execution report persistence failed.")

    if result.status == ExecutionStatus.ROLLED_BACK:
        print(
            "\n[ROLLED BACK] Original configuration "
            "restored and verified."
        )
        return 1

    if result.status == ExecutionStatus.ROLLBACK_FAILED:
        print(
            "\n[CRITICAL] Automatic rollback could not be verified."
        )
        return 1

    print("\n[FAILED] Remediation execution did not complete.")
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

    history_parser = subparsers.add_parser(
        "history",
        help="Browse historical audit reports.",
    )

    history_subparsers = history_parser.add_subparsers(
        dest="history_action",
        required=True,
    )

    history_list_parser = history_subparsers.add_parser(
        "list",
        help="List historical audit reports.",
    )
    history_list_parser.add_argument(
        "--reports-root",
        default="reports",
        help="Root directory containing JSON audit reports.",
    )
    history_list_parser.add_argument(
        "--all-versions",
        action="store_true",
        help="List every report file, including older exports of a run.",
    )
    history_list_parser.add_argument(
        "--device",
        help="Filter by network device.",
    )
    history_list_parser.add_argument(
        "--status",
        choices=["compliant", "drift", "invalid"],
        help="Filter by audit status.",
    )
    history_list_parser.set_defaults(handler=_run_history_list)

    history_show_parser = history_subparsers.add_parser(
        "show",
        help="Show one historical audit report.",
    )
    history_show_parser.add_argument(
        "--reports-root",
        default="reports",
        help="Root directory containing JSON audit reports.",
    )
    history_show_parser.add_argument(
        "--report",
        required=True,
        help="Path to the JSON audit report.",
    )
    history_show_parser.set_defaults(handler=_run_history_show)

    backup_parser = subparsers.add_parser(
        "backup",
        help="Create and verify configuration backups.",
    )

    backup_subparsers = backup_parser.add_subparsers(
        dest="backup_action",
        required=True,
    )

    backup_create_parser = backup_subparsers.add_parser(
        "create",
        help="Create a versioned filesystem backup.",
    )
    backup_create_parser.add_argument(
        "--source-dir",
        required=True,
        help="Directory containing FRR configuration files.",
    )
    backup_create_parser.add_argument(
        "--runtime-dir",
        help="Optional directory containing Ansible runtime evidence.",
    )
    backup_create_parser.add_argument(
        "--device",
        required=True,
        help="Network device identifier.",
    )
    backup_create_parser.add_argument(
        "--backup-id",
        help="Optional unique backup identifier.",
    )
    backup_create_parser.add_argument(
        "--backups-root",
        default="backups/automated",
        help="Root directory for automated backups.",
    )
    backup_create_parser.set_defaults(handler=_run_backup_create)

    backup_verify_parser = backup_subparsers.add_parser(
        "verify",
        help="Verify a backup and its SHA-256 manifest.",
    )
    backup_verify_parser.add_argument(
        "--path",
        required=True,
        help="Path to the backup directory.",
    )
    backup_verify_parser.add_argument(
        "--backups-root",
        default="backups/automated",
        help="Root directory for automated backups.",
    )
    backup_verify_parser.set_defaults(handler=_run_backup_verify)

    restore_parser = subparsers.add_parser(
        "restore",
        help="Restore verified backups into a sandbox.",
    )

    restore_subparsers = restore_parser.add_subparsers(
        dest="restore_action",
        required=True,
    )

    restore_sandbox_parser = restore_subparsers.add_parser(
        "sandbox",
        help="Restore configuration into an isolated sandbox.",
    )

    restore_sandbox_parser.add_argument(
        "--backup",
        required=True,
        help="Path to the verified backup directory.",
    )

    restore_sandbox_parser.add_argument(
        "--backups-root",
        default="backups/automated",
        help="Root directory containing backups.",
    )

    restore_sandbox_parser.add_argument(
        "--sandbox-root",
        default="/tmp/nca-restore",
        help="Private sandbox directory under the system temp directory.",
    )

    restore_sandbox_parser.set_defaults(
        handler=_run_restore_sandbox
    )

    remediation_parser = subparsers.add_parser(
        "remediation",
        help="Plan and execute policy-checked remediation changes.",
    )

    remediation_subparsers = remediation_parser.add_subparsers(
        dest="remediation_action",
        required=True,
    )

    remediation_plan_parser = remediation_subparsers.add_parser(
        "plan",
        help="Generate a non-executing remediation plan.",
    )

    remediation_plan_parser.add_argument(
        "--desired",
        required=True,
        help="Path to desired FRR configuration.",
    )

    remediation_plan_parser.add_argument(
        "--evidence",
        required=True,
        help="Path to actual running-configuration evidence.",
    )

    remediation_plan_parser.add_argument(
        "--device",
        required=True,
        help="Network device identifier.",
    )

    remediation_plan_parser.add_argument(
        "--report",
        help="Optional JSON remediation report output path.",
    )

    remediation_plan_parser.add_argument(
        "--run-id",
        help="Unique report identifier. Required with --report.",
    )

    remediation_plan_parser.add_argument(
        "--allow-add",
        action="append",
        default=[],
        help="Exact command allowed for ADD. Repeat for multiple commands.",
    )

    remediation_plan_parser.add_argument(
        "--allow-remove",
        action="append",
        default=[],
        help="Exact command allowed for REMOVE. Repeat for multiple commands.",
    )

    remediation_plan_parser.set_defaults(
        handler=_run_remediation_plan
    )

    remediation_execute_parser = remediation_subparsers.add_parser(
        "execute",
        help="Execute an approved remediation plan using mock mode.",
    )

    _add_input_arguments(remediation_execute_parser)

    remediation_execute_parser.add_argument(
        "--device",
        required=True,
        help="Network device identifier.",
    )

    remediation_execute_parser.add_argument(
        "--run-id",
        required=True,
        help="Unique remediation run identifier.",
    )

    remediation_execute_parser.add_argument(
        "--approval",
        required=True,
        help="Path to the approved remediation JSON file.",
    )

    remediation_execute_parser.add_argument(
        "--backup-root",
        required=True,
        help="Root directory for verified configuration backups.",
    )

    remediation_execute_parser.add_argument(
        "--report-dir",
        required=True,
        help="Existing directory for execution reports.",
    )

    remediation_execute_parser.add_argument(
        "--allow-add",
        action="append",
        default=[],
        help="Exact command allowed for ADD. Repeat as needed.",
    )

    remediation_execute_parser.add_argument(
        "--allow-remove",
        action="append",
        default=[],
        help="Exact command allowed for REMOVE. Repeat as needed.",
    )

    remediation_execute_parser.add_argument(
        "--mock",
        action="store_true",
        required=True,
        help="Required explicit confirmation to use MockFRRAdapter.",
    )

    remediation_execute_parser.set_defaults(
        handler=_run_remediation_execute
    )

    approval_parser = subparsers.add_parser(
        "approval",
        help="Create and verify remediation approvals.",
    )

    approval_subparsers = approval_parser.add_subparsers(
        dest="approval_action",
        required=True,
    )

    approval_create_parser = approval_subparsers.add_parser(
        "create",
        help="Create approval for a READY remediation plan.",
    )

    approval_create_parser.add_argument(
        "--desired",
        required=True,
        help="Path to desired FRR configuration.",
    )
    approval_create_parser.add_argument(
        "--evidence",
        required=True,
        help="Path to actual running-configuration evidence.",
    )
    approval_create_parser.add_argument(
        "--device",
        required=True,
        help="Network device identifier.",
    )
    approval_create_parser.add_argument(
        "--run-id",
        required=True,
        help="Unique remediation run identifier.",
    )
    approval_create_parser.add_argument(
        "--approved-by",
        required=True,
        help="Operator identifier recorded in the approval.",
    )
    approval_create_parser.add_argument(
        "--ttl-minutes",
        type=int,
        default=15,
        help="Approval lifetime in minutes (1-60).",
    )
    approval_create_parser.add_argument(
        "--output",
        required=True,
        help="New approval JSON file path.",
    )
    approval_create_parser.add_argument(
        "--allow-add",
        action="append",
        default=[],
        help="Exact command allowed for ADD. Repeat as needed.",
    )
    approval_create_parser.add_argument(
        "--allow-remove",
        action="append",
        default=[],
        help="Exact command allowed for REMOVE. Repeat as needed.",
    )
    approval_create_parser.set_defaults(
        handler=_run_approval_create
    )

    approval_inspect_parser = approval_subparsers.add_parser(
        "inspect",
        help="Inspect a structurally valid approval file.",
    )
    approval_inspect_parser.add_argument(
        "--approval",
        required=True,
        help="Path to approval JSON file.",
    )
    approval_inspect_parser.set_defaults(
        handler=_run_approval_inspect
    )

    approval_verify_parser = approval_subparsers.add_parser(
        "verify",
        help="Verify approval against the current remediation plan.",
    )
    approval_verify_parser.add_argument(
        "--approval",
        required=True,
        help="Path to approval JSON file.",
    )
    approval_verify_parser.add_argument(
        "--desired",
        required=True,
        help="Path to desired FRR configuration.",
    )
    approval_verify_parser.add_argument(
        "--evidence",
        required=True,
        help="Path to actual running-configuration evidence.",
    )
    approval_verify_parser.add_argument(
        "--device",
        required=True,
        help="Network device identifier.",
    )
    approval_verify_parser.add_argument(
        "--run-id",
        required=True,
        help="Remediation run identifier.",
    )
    approval_verify_parser.add_argument(
        "--allow-add",
        action="append",
        default=[],
        help="Exact command allowed for ADD. Repeat as needed.",
    )
    approval_verify_parser.add_argument(
        "--allow-remove",
        action="append",
        default=[],
        help="Exact command allowed for REMOVE. Repeat as needed.",
    )
    approval_verify_parser.set_defaults(
        handler=_run_approval_verify
    )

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
