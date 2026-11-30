"""Safe sandbox restoration for verified FRR backups."""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from scripts.config_audit.backup import (
    BackupError,
    BackupRepository,
)


class RestoreError(ValueError):
    """Raised when a restoration operation is invalid."""


@dataclass(frozen=True, slots=True)
class RestoreResult:
    backup_id: str
    device: str
    target_dir: str
    restored_files: tuple[str, ...]


class BackupRestorer:
    """Restore verified configuration files into a new sandbox."""

    def __init__(self, backups_root):
        self.repository = BackupRepository(backups_root)
        self.backups_root = (
            Path(backups_root).expanduser().resolve()
        )

    def restore_to_directory(self, backup_path, target_dir):
        candidate = Path(backup_path).expanduser()

        if candidate.is_symlink():
            raise RestoreError("Backup path cannot be a symlink.")

        try:
            backup = candidate.resolve(strict=True)
            backup.relative_to(self.backups_root)
        except (OSError, ValueError) as exc:
            raise RestoreError(
                "Backup must exist inside the configured backup root."
            ) from exc

        try:
            verification = self.repository.verify_backup(backup)
        except (BackupError, OSError) as exc:
            raise RestoreError(
                f"Backup integrity verification failed: {exc}"
            ) from exc

        target_arg = Path(target_dir).expanduser()

        if target_arg.name in {"", ".", ".."}:
            raise RestoreError("Invalid restoration target.")

        if target_arg.is_symlink():
            raise RestoreError("Target directory cannot be a symlink.")

        parent_arg = target_arg.parent

        try:
            parent = parent_arg.resolve(strict=True)
        except OSError as exc:
            raise RestoreError(
                "Restoration target parent must already exist."
            ) from exc

        if not parent.is_dir():
            raise RestoreError("Target parent must be a directory.")

        target = parent / target_arg.name

        if target.exists() or target.is_symlink():
            raise FileExistsError(
                f"Restoration target already exists: {target}"
            )

        # Restoration must not modify the backup repository.
        if (
            target == self.backups_root
            or target in self.backups_root.parents
            or self.backups_root in target.parents
        ):
            raise RestoreError(
                "Restoration target must be outside backup repository."
            )

        if (
            target == backup
            or target in backup.parents
            or backup in target.parents
        ):
            raise RestoreError(
                "Restoration target overlaps backup source."
            )

        manifest_path = backup / "manifest.json"

        try:
            manifest = json.loads(
                manifest_path.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise RestoreError("Unable to read backup manifest.") from exc

        entries = manifest["files"]

        config_entries = [
            item for item in entries
            if item["path"].startswith("config/")
        ]

        if not config_entries:
            raise RestoreError(
                "Backup contains no restorable configuration files."
            )

        staging = Path(
            tempfile.mkdtemp(
                prefix=".nca-restore-",
                dir=parent,
            )
        )

        os.chmod(staging, 0o700)

        restored = []

        try:
            for item in config_entries:
                relative = Path(item["path"])
                name = relative.name

                source = backup / relative
                destination = staging / name

                if source.is_symlink() or not source.is_file():
                    raise RestoreError(
                        f"Invalid backup source: {relative}"
                    )

                content = source.read_bytes()

                actual_hash = hashlib.sha256(content).hexdigest()

                if (
                    len(content) != item["size_bytes"]
                    or actual_hash != item["sha256"]
                ):
                    raise RestoreError(
                        f"Backup changed during restoration: {relative}"
                    )

                with destination.open("xb") as stream:
                    stream.write(content)
                    stream.flush()
                    os.fsync(stream.fileno())

                os.chmod(destination, int(item["source_mode"], 8))

                restored.append(name)

            if target.exists() or target.is_symlink():
                raise FileExistsError(
                    f"Restoration target already exists: {target}"
                )

            os.rename(staging, target)

        except Exception:
            shutil.rmtree(staging, ignore_errors=True)
            raise

        return RestoreResult(
            backup_id=verification.backup_id,
            device=verification.device,
            target_dir=str(target),
            restored_files=tuple(sorted(restored)),
        )
