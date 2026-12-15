"""Collect live backups and prepare verified FRR candidates for isolated recovery."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

from scripts.config_audit.backup import (
    BackupRepository, DEFAULT_CONFIG_FILES, DEFAULT_RUNTIME_FILES,
)
from scripts.config_audit.normalizer import normalize_frr_config
from scripts.config_audit.restore import BackupRestorer
from scripts.network.three_node import (
    DEVICES, RUN_ID, docker, identify, read_runtime, validate_target,
)


ROOT = Path("backups/automated")
EXPECTED = {f"config/{name}" for name in DEFAULT_CONFIG_FILES} | {
    f"runtime/{name}" for name in DEFAULT_RUNTIME_FILES
}


def capture(repository, device, backup_id, work):
    """Read exactly three startup files and the independent running state."""
    container = identify("live", device)
    config = work / "config"
    runtime = work / "runtime"
    config.mkdir(mode=0o700)
    runtime.mkdir(mode=0o700)
    for name in DEFAULT_CONFIG_FILES:
        docker("cp", f"{container}:/etc/frr/{name}", str(config / name))
    version, running = read_runtime(container, device)
    (runtime / "version.txt").write_text(version, encoding="utf-8")
    (runtime / "running-config.txt").write_text(running, encoding="utf-8")
    if identify("live", device) != container:
        raise ValueError("Container changed during capture")
    repository.create_backup(config, device, backup_id=backup_id, runtime_dir=runtime)


def recovery_candidate(device, data):
    """Render supported runtime entries only. Never execute a raw transcript."""
    running = data.decode("utf-8")
    if not running.rstrip().endswith("\nend"):
        raise ValueError("Incomplete FRR capture")
    original = normalize_frr_config(running, evidence=True)
    lines = []
    for entry in original.entries:
        if entry.kind == "block":
            lines.append("!")
        lines.append(" " * len(entry.path) + entry.command)
    candidate = "\n".join(lines) + "\n!\n"
    if validate_target(device, candidate).entries != original.entries:
        raise ValueError("Runtime candidate changed during conversion")
    return candidate


def verify(repository, device, backup_id, work, *, prepare=False):
    """Rehearse a filesystem restore and verify every restored byte and mode."""
    root = repository.backups_root
    backup = root / device / backup_id
    if root.is_symlink() or backup.parent.is_symlink() or backup.is_symlink():
        raise ValueError("Unexpected link in backup path")
    result = repository.verify_backup(backup)
    raw = (backup / "manifest.json").read_bytes()
    if sha256(raw).hexdigest() != result.manifest_sha256:
        raise ValueError("Manifest changed during verification")
    files = {entry["path"]: entry for entry in json.loads(raw)["files"]}
    if set(files) != EXPECTED:
        raise ValueError("Three-node backups require exactly five files")

    restored = work / "restored"
    BackupRestorer(root).restore_to_directory(backup, restored)
    for name in DEFAULT_CONFIG_FILES:
        path = restored / name
        item = files[f"config/{name}"]
        if (sha256(path.read_bytes()).hexdigest() != item["sha256"]
                or path.stat().st_mode & 0o777 != int(item["source_mode"], 8)):
            raise ValueError(f"Filesystem restore mismatch for {name}")

    summary = {
        "device": device, "backup_id": backup_id,
        "verified_files": result.verified_files, "restored_files": len(DEFAULT_CONFIG_FILES),
        "manifest_sha256": result.manifest_sha256,
    }
    if prepare:
        data = (backup / "runtime/running-config.txt").read_bytes()
        if sha256(data).hexdigest() != files["runtime/running-config.txt"]["sha256"]:
            raise ValueError("Runtime evidence changed during verification")
        summary["candidate"] = recovery_candidate(device, data)
    return summary


def run(action, device, backup_id):
    if device not in DEVICES or not RUN_ID.fullmatch(backup_id):
        raise ValueError("Invalid device or backup timestamp")
    if ROOT.parent.is_symlink() or ROOT.is_symlink() or (ROOT / device).is_symlink():
        raise ValueError("Backup directories cannot be symlinks")
    with tempfile.TemporaryDirectory(prefix="nca-three-node-") as folder:
        work = Path(folder)
        repository = BackupRepository(work / "preview" if action == "preview" else ROOT)
        if action in ("capture", "preview"):
            capture(repository, device, backup_id, work)
        return verify(repository, device, backup_id, work, prepare=action == "prepare")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["preview", "capture", "verify", "prepare"])
    parser.add_argument("device", choices=DEVICES)
    parser.add_argument("backup_id")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        print(json.dumps(run(**vars(args))))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"{args.device} {args.action} failed: {exc}\n")


if __name__ == "__main__":
    main()
