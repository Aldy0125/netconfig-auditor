"""Secure filesystem backup and integrity verification."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import tempfile
import uuid


BACKUP_SCHEMA_VERSION = "1.0"

DEFAULT_CONFIG_FILES = (
    "daemons",
    "frr.conf",
    "vtysh.conf",
)

DEFAULT_RUNTIME_FILES = (
    "running-config.txt",
    "version.txt",
)


class BackupError(ValueError):
    """Raised when backup creation or verification fails."""


@dataclass(frozen=True, slots=True)
class BackupFileRecord:
    path: str
    size_bytes: int
    sha256: str
    source_mode: str


@dataclass(frozen=True, slots=True)
class BackupRecord:
    backup_id: str
    device: str
    created_at: str
    backup_path: str
    files: tuple[BackupFileRecord, ...]


@dataclass(frozen=True, slots=True)
class BackupVerification:
    backup_id: str
    device: str
    backup_path: str
    verified_files: int
    manifest_sha256: str


def _validate_component(value, name):
    if (
        not isinstance(value, str)
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value)
    ):
        raise BackupError(f"Invalid {name}.")

    return value


def _sha256(content):
    return hashlib.sha256(content).hexdigest()


def _write_bytes(path, content, mode=0o600):
    with path.open("xb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())

    os.chmod(path, mode)


def _validate_timestamp(value):
    if not isinstance(value, str):
        raise BackupError("Invalid backup timestamp.")

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise BackupError("Invalid backup timestamp.") from exc

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise BackupError("Backup timestamp must include timezone.")

    return parsed


def _read_source_files(source_dir, filenames):
    source_arg = Path(source_dir).expanduser()

    if source_arg.is_symlink():
        raise BackupError("Source directory cannot be a symlink.")

    try:
        source = source_arg.resolve(strict=True)
    except OSError as exc:
        raise BackupError("Source directory is unavailable.") from exc

    if not source.is_dir():
        raise BackupError("Source must be a directory.")

    if (
        isinstance(filenames, (str, bytes))
        or not filenames
    ):
        raise BackupError("At least one source filename is required.")

    if len(set(filenames)) != len(filenames):
        raise BackupError("Duplicate source filenames are not allowed.")

    result = []

    for name in sorted(filenames):
        if (
            not isinstance(name, str)
            or not name
            or Path(name).name != name
            or "/" in name
            or "\\" in name
            or name in {".", ".."}
        ):
            raise BackupError("Invalid source filename.")

        path = source / name

        try:
            before = path.lstat()
        except OSError as exc:
            raise BackupError(
                f"Required backup file is unavailable: {name}"
            ) from exc

        if not stat.S_ISREG(before.st_mode):
            raise BackupError(
                f"Source must be a regular non-symlink file: {name}"
            )

        try:
            with path.open("rb") as stream:
                content = stream.read()
        except OSError as exc:
            raise BackupError(
                f"Unable to read source file: {name}"
            ) from exc

        after = path.stat()

        if (
            before.st_ino != after.st_ino
            or before.st_size != len(content)
            or before.st_mtime_ns != after.st_mtime_ns
        ):
            raise BackupError(
                f"Source file changed during backup: {name}"
            )

        result.append(
            (
                name,
                content,
                format(stat.S_IMODE(before.st_mode), "04o"),
            )
        )

    return source, result


def _parse_manifest(manifest, backup_path):
    if not isinstance(manifest, dict):
        raise BackupError("Manifest must be a JSON object.")

    if manifest.get("schema_version") != BACKUP_SCHEMA_VERSION:
        raise BackupError("Unsupported backup schema version.")

    metadata = manifest.get("backup")

    if not isinstance(metadata, dict):
        raise BackupError("Invalid backup metadata.")

    backup_id = _validate_component(
        metadata.get("backup_id"), "backup ID"
    )

    device = _validate_component(
        metadata.get("device"), "device"
    )

    created_at = metadata.get("created_at")
    _validate_timestamp(created_at)

    backup_type = metadata.get("backup_type")
    if backup_type not in {"filesystem", "filesystem+runtime"}:
        raise BackupError("Unsupported backup type.")

    if backup_path.name != backup_id:
        raise BackupError("Backup ID does not match directory.")

    if backup_path.parent.name != device:
        raise BackupError("Device does not match backup directory.")

    files = manifest.get("files")

    if not isinstance(files, list) or not files:
        raise BackupError("Manifest must contain backup files.")

    records = []
    seen = set()
    top_level_dirs = set()

    for item in files:
        if not isinstance(item, dict):
            raise BackupError("Invalid manifest file entry.")

        relative = item.get("path")

        if not isinstance(relative, str):
            raise BackupError("Invalid backup file path.")

        pure_path = PurePosixPath(relative)

        if (
            pure_path.is_absolute()
            or ".." in pure_path.parts
            or len(pure_path.parts) != 2
            or pure_path.parts[0] not in {"config", "runtime"}
            or "\\" in relative
            or pure_path.as_posix() != relative
        ):
            raise BackupError("Unsafe backup file path.")

        if relative in seen:
            raise BackupError("Duplicate backup file path.")

        seen.add(relative)
        top_level_dirs.add(pure_path.parts[0])

        size = item.get("size_bytes")

        if (
            not isinstance(size, int)
            or isinstance(size, bool)
            or size < 0
        ):
            raise BackupError("Invalid backup file size.")

        digest = item.get("sha256")

        if (
            not isinstance(digest, str)
            or not re.fullmatch(r"[0-9a-f]{64}", digest)
        ):
            raise BackupError("Invalid backup file SHA-256.")

        source_mode = item.get("source_mode")

        if (
            not isinstance(source_mode, str)
            or not re.fullmatch(r"0[0-7]{3}", source_mode)
        ):
            raise BackupError("Invalid source file mode.")

        records.append(
            BackupFileRecord(
                path=relative,
                size_bytes=size,
                sha256=digest,
                source_mode=source_mode,
            )
        )

    if backup_type == "filesystem" and top_level_dirs != {"config"}:
        raise BackupError("Filesystem backup must contain config files only.")

    if backup_type == "filesystem+runtime" and top_level_dirs != {
        "config", "runtime"
    }:
        raise BackupError("Combined backup must contain config and runtime files.")

    return backup_id, device, created_at, tuple(records)


class BackupRepository:
    """Versioned filesystem backup repository."""

    def __init__(self, backups_root):
        self.backups_root = Path(
            backups_root
        ).expanduser()

    def create_backup(
        self,
        source_dir,
        device,
        backup_id=None,
        filenames=DEFAULT_CONFIG_FILES,
        runtime_dir=None,
        runtime_filenames=DEFAULT_RUNTIME_FILES,
    ):
        device = _validate_component(device, "device")

        if backup_id is None:
            timestamp = datetime.now(timezone.utc).strftime(
                "%Y%m%dT%H%M%S%fZ"
            )
            backup_id = f"{timestamp}-{uuid.uuid4().hex[:8]}"

        backup_id = _validate_component(
            backup_id, "backup ID"
        )

        source, source_files = _read_source_files(
            source_dir, filenames
        )

        runtime_source = None
        runtime_files = []

        if runtime_dir is not None:
            runtime_source, runtime_files = _read_source_files(
                runtime_dir, runtime_filenames
            )

        root_input = self.backups_root

        if root_input.is_symlink():
            raise BackupError("Backup root cannot be a symlink.")

        root_existed = root_input.exists()

        root_input.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700,
        )

        root = root_input.resolve(strict=True)

        if not root_existed:
            os.chmod(root, 0o700)

        if not root.is_dir():
            raise BackupError("Backup root must be a directory.")

        for candidate in (source, runtime_source):
            if candidate is None:
                continue
            if (
                candidate == root
                or root in candidate.parents
                or candidate in root.parents
            ):
                raise BackupError(
                    "Source and backup directories cannot overlap."
                )

        device_root = root / device

        if device_root.is_symlink():
            raise BackupError("Device backup directory cannot be a symlink.")

        device_existed = device_root.exists()

        device_root.mkdir(
            mode=0o700,
            exist_ok=True,
        )

        if not device_existed:
            os.chmod(device_root, 0o700)

        if not device_root.is_dir():
            raise BackupError("Device backup path must be a directory.")

        final_path = device_root / backup_id

        if final_path.exists() or final_path.is_symlink():
            raise FileExistsError(
                f"Backup already exists: {final_path}"
            )

        created_at = datetime.now(timezone.utc).isoformat(
            timespec="microseconds"
        )

        staging = Path(
            tempfile.mkdtemp(
                prefix=".staging-",
                dir=device_root,
            )
        )

        try:
            config_dir = staging / "config"
            config_dir.mkdir(mode=0o700)

            records = []

            for name, content, source_mode in source_files:
                relative = f"config/{name}"
                destination = config_dir / name
                _write_bytes(destination, content)
                records.append(
                    BackupFileRecord(
                        path=relative,
                        size_bytes=len(content),
                        sha256=_sha256(content),
                        source_mode=source_mode,
                    )
                )

            if runtime_files:
                runtime_output = staging / "runtime"
                runtime_output.mkdir(mode=0o700)

                for name, content, source_mode in runtime_files:
                    relative = f"runtime/{name}"
                    destination = runtime_output / name
                    _write_bytes(destination, content)
                    records.append(
                        BackupFileRecord(
                            path=relative,
                            size_bytes=len(content),
                            sha256=_sha256(content),
                            source_mode=source_mode,
                        )
                    )

            backup_metadata = {
                "backup_id": backup_id,
                "device": device,
                "created_at": created_at,
                "backup_type": (
                    "filesystem+runtime"
                    if runtime_files else "filesystem"
                ),
                "source_directory": str(source),
            }

            if runtime_source is not None:
                backup_metadata["runtime_source_directory"] = str(
                    runtime_source
                )

            manifest = {
                "schema_version": BACKUP_SCHEMA_VERSION,
                "backup": backup_metadata,
                "files": [
                    {
                        "path": item.path,
                        "size_bytes": item.size_bytes,
                        "sha256": item.sha256,
                        "source_mode": item.source_mode,
                    }
                    for item in records
                ],
            }

            manifest_bytes = (
                json.dumps(
                    manifest,
                    indent=2,
                    sort_keys=True,
                    ensure_ascii=False,
                    allow_nan=False,
                ) + "\n"
            ).encode("utf-8")

            _write_bytes(
                staging / "manifest.json",
                manifest_bytes,
            )

            checksum_records = {
                item.path: item.sha256
                for item in records
            }

            checksum_records["manifest.json"] = _sha256(
                manifest_bytes
            )

            checksum_content = "".join(
                f"{digest}  {name}\n"
                for name, digest in sorted(
                    checksum_records.items()
                )
            ).encode("utf-8")

            _write_bytes(
                staging / "SHA256SUMS",
                checksum_content,
            )

            os.rename(staging, final_path)

        except Exception:
            shutil.rmtree(staging, ignore_errors=True)
            raise

        return BackupRecord(
            backup_id=backup_id,
            device=device,
            created_at=created_at,
            backup_path=str(final_path),
            files=tuple(records),
        )

    def verify_backup(self, backup_path):
        candidate = Path(backup_path).expanduser()

        if candidate.is_symlink():
            raise BackupError("Backup directory cannot be a symlink.")

        try:
            path = candidate.resolve(strict=True)
        except OSError as exc:
            raise BackupError("Backup directory does not exist.") from exc

        if not path.is_dir():
            raise BackupError("Backup path must be a directory.")

        manifest_path = path / "manifest.json"
        checksums_path = path / "SHA256SUMS"

        for item in (manifest_path, checksums_path):
            if item.is_symlink() or not item.is_file():
                raise BackupError(
                    f"Required backup metadata missing: {item.name}"
                )

        try:
            manifest_bytes = manifest_path.read_bytes()
            manifest = json.loads(manifest_bytes.decode("utf-8"))
            checksums_text = checksums_path.read_text(
                encoding="utf-8"
            )
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise BackupError("Unable to read backup metadata.") from exc

        backup_id, device, _, records = _parse_manifest(
            manifest, path
        )

        expected_checksums = {}

        for record in records:
            file_path = path / record.path

            if file_path.is_symlink() or not file_path.is_file():
                raise BackupError(
                    f"Backup file missing or invalid: {record.path}"
                )

            try:
                content = file_path.read_bytes()
            except OSError as exc:
                raise BackupError(
                    f"Unable to read backup file: {record.path}"
                ) from exc

            if len(content) != record.size_bytes:
                raise BackupError(
                    f"Backup file size mismatch: {record.path}"
                )

            actual_hash = _sha256(content)

            if actual_hash != record.sha256:
                raise BackupError(
                    f"Backup SHA-256 mismatch: {record.path}"
                )

            expected_checksums[record.path] = actual_hash

        manifest_hash = _sha256(manifest_bytes)
        expected_checksums["manifest.json"] = manifest_hash

        parsed_checksums = {}

        for line in checksums_text.splitlines():
            parts = line.split("  ", 1)

            if len(parts) != 2:
                raise BackupError("Invalid SHA256SUMS format.")

            digest, name = parts

            if (
                not re.fullmatch(r"[0-9a-f]{64}", digest)
                or name in parsed_checksums
            ):
                raise BackupError("Invalid SHA256SUMS entry.")

            parsed_checksums[name] = digest

        if parsed_checksums != expected_checksums:
            raise BackupError("SHA256SUMS manifest mismatch.")

        expected_files = (
            set(expected_checksums)
            | {"SHA256SUMS"}
        )

        actual_files = set()

        for item in path.rglob("*"):
            if item.is_symlink():
                raise BackupError("Symlinks are not allowed in backups.")

            if item.is_file():
                actual_files.add(
                    item.relative_to(path).as_posix()
                )
            elif not item.is_dir():
                raise BackupError("Unsupported file type in backup.")

        if actual_files != expected_files:
            raise BackupError("Unexpected backup files detected.")

        return BackupVerification(
            backup_id=backup_id,
            device=device,
            backup_path=str(path),
            verified_files=len(records),
            manifest_sha256=manifest_hash,
        )
