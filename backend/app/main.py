import json
import os
import secrets
from datetime import datetime
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, ValidationError

from scripts.config_audit.backup import BackupError, BackupRepository

from backend.app.experiments import ExperimentDataError, load_public_experiment

from scripts.config_audit.history import (
    AuditHistoryError,
    AuditHistoryRecord,
    AuditHistoryRepository,
    AuditRunConflict,
    unique_runs,
)


app = FastAPI(
    title="NetConfig Auditor API",
    description="Network Configuration Auditing and Automation API",
    version="1.0.0",
)


_allowed_origins = {
    origin.strip()
    for origin in os.environ.get(
        "NETCONFIG_CORS_ORIGINS",
        (
            "http://127.0.0.1:5173,"
            "http://localhost:5173,"
            "https://dashboard.alldyputra.my.id"
        ),
    ).split(",")
    if origin.strip()
}

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(_allowed_origins),
    allow_credentials=False,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["Accept", "Authorization", "Content-Type"],
)


bearer_scheme = HTTPBearer(auto_error=False)


@app.middleware("http")
async def prevent_private_response_storage(request: Request, call_next):
    response = await call_next(request)
    if request.url.path == "/api/v1" or request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def require_api_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
):
    expected_token = os.environ.get("NETCONFIG_API_TOKEN")

    if not expected_token:
        raise HTTPException(
            status_code=503,
            detail="Private API authentication is not configured.",
        )

    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not secrets.compare_digest(
            credentials.credentials.encode("utf-8"),
            expected_token.encode("utf-8"),
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Valid bearer authentication is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )



class DashboardStatusCounts(BaseModel):
    compliant: int
    drift: int
    invalid: int


class DashboardSummaryResponse(BaseModel):
    total_audits: int
    status_counts: DashboardStatusCounts
    average_compliance_score_percent: float | None
    devices_with_history: int
    latest_audit_at: datetime | None


class AuditHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    report_path: str
    schema_version: str
    run_id: str
    device: str
    generated_at: datetime
    evidence_source: str
    status: Literal["compliant", "drift", "invalid"]
    compliance_score_percent: float
    desired_entries: int
    actual_entries: int
    exact_matches: int
    total_changes: int
    added: int
    removed: int
    modified: int
    desired_sha256: str
    actual_sha256: str
    evidence_raw_sha256: str | None
    evidence_size_bytes: int | None


class AuditHistoryChangeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    change_type: Literal["added", "removed", "modified"]
    path: list[str]
    command: str
    line_number: int
    previous_command: str | None


class AuditDetailResponse(AuditHistoryItem):
    changes: list[AuditHistoryChangeResponse]


class AuditHistoryListResponse(BaseModel):
    items: list[AuditHistoryItem]
    total: int
    limit: int
    offset: int


class DeviceInterface(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    ipv4_address: str | None = None


class OspfNetwork(BaseModel):
    model_config = ConfigDict(extra="ignore")

    prefix: str
    area: str


class DeviceOspf(BaseModel):
    model_config = ConfigDict(extra="ignore")

    enabled: bool
    networks: list[OspfNetwork]


class DeviceManifestItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    device_type: str
    management_ip: str
    router_id: str | None = None
    interfaces: list[DeviceInterface]
    ospf: DeviceOspf


class DeviceManifest(BaseModel):
    schema_version: Literal["1.0"]
    devices: list[DeviceManifestItem]


class DeviceResponse(DeviceManifestItem):
    connection_status: Literal["unknown"] = "unknown"
    data_source: Literal["declared_manifest"] = "declared_manifest"


class DeviceListResponse(BaseModel):
    items: list[DeviceResponse]
    total: int


class BackupItemResponse(BaseModel):
    backup_id: str
    device: str
    backup_type: Literal["filesystem", "filesystem+runtime"] | None
    created_at: datetime | None
    file_count: int | None
    total_size_bytes: int | None
    integrity_status: Literal["verified", "failed"]
    verified_files: int | None


class BackupListResponse(BaseModel):
    items: list[BackupItemResponse]
    total: int
    limit: int
    offset: int


def get_history_repository(request: Request) -> AuditHistoryRepository:
    default_reports_root = Path(__file__).resolve().parents[2] / "reports"

    reports_root = getattr(
        request.app.state,
        "reports_root",
        default_reports_root,
    )

    return AuditHistoryRepository(reports_root)


def load_device_manifest(request: Request) -> list[DeviceManifestItem]:
    default_manifest = (
        Path(__file__).resolve().parents[1]
        / "config"
        / "devices.json"
    )

    manifest_path = getattr(
        request.app.state,
        "device_manifest_path",
        default_manifest,
    )

    try:
        payload = json.loads(
            Path(manifest_path).expanduser().read_text(encoding="utf-8")
        )
        manifest = DeviceManifest.model_validate(payload)

    except (
        OSError,
        UnicodeError,
        json.JSONDecodeError,
        ValidationError,
    ) as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to read device manifest.",
        ) from exc

    names = [device.name for device in manifest.devices]

    if len(names) != len(set(names)):
        raise HTTPException(
            status_code=500,
            detail="Device manifest contains duplicate device names.",
        )

    return manifest.devices


@app.get(
    "/api/public/experiments/normal-operation",
    tags=["Public Experiments"],
)
def public_normal_operation_experiment():
    try:
        return load_public_experiment()
    except ExperimentDataError as exc:
        raise HTTPException(
            status_code=503,
            detail="Experiment data is temporarily unavailable.",
        ) from exc


def _read_runs(
    request: Request, *, device: str | None = None, run_id: str | None = None
) -> tuple[list[AuditHistoryRecord], int]:
    """Resolve compatible versions before filtering by outcome or paginating."""
    try:
        files = get_history_repository(request).list_records(device=device)
        if run_id is not None:
            files = [r for r in files if r.run_id == run_id]
        return unique_runs(files), len(files)
    except AuditRunConflict as exc:
        raise HTTPException(
            status_code=409,
            detail="Audit report identifier is ambiguous.",
        ) from exc
    except AuditHistoryError as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to read audit history.",
        ) from exc


@app.get(
    "/api/public/summary",
    tags=["Public Dashboard"],
)
def public_dashboard_summary(request: Request, include_counts: bool = False):
    records, file_count = _read_runs(request)
    summary = _summarize_runs(records)

    # Explicit public allowlist: never expose device identifiers,
    # configuration hashes, report paths, or raw audit records.
    payload = {
        "total_audits": summary.total_audits,
        "status_counts": summary.status_counts.model_dump(),
        "average_compliance_score_percent":
            summary.average_compliance_score_percent,
        "devices_with_history": summary.devices_with_history,
        "latest_audit_at": summary.latest_audit_at,
    }
    if include_counts:
        payload["report_files"] = file_count
        payload["evidence_sources"] = len({r.evidence_source for r in records})
    return payload


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "netconfig-auditor-api",
    }


@app.get(
    "/api/v1/dashboard/summary",
    response_model=DashboardSummaryResponse,
    tags=["Dashboard"],
    dependencies=[Depends(require_api_token)],
)
def dashboard_summary(request: Request) -> DashboardSummaryResponse:
    records, _ = _read_runs(request)
    return _summarize_runs(records)


def _summarize_runs(records: list[AuditHistoryRecord]) -> DashboardSummaryResponse:
    status_counts = {
        status: sum(record.status == status for record in records)
        for status in ("compliant", "drift", "invalid")
    }

    total_audits = len(records)

    average_compliance = (
        round(
            sum(record.compliance_score_percent for record in records)
            / total_audits,
            2,
        )
        if total_audits
        else None
    )

    return DashboardSummaryResponse(
        total_audits=total_audits,
        status_counts=DashboardStatusCounts(**status_counts),
        average_compliance_score_percent=average_compliance,
        devices_with_history=len({record.device for record in records}),
        latest_audit_at=records[0].generated_at if records else None,
    )


@app.get(
    "/api/v1/audits",
    response_model=AuditHistoryListResponse,
    tags=["Audits"],
    dependencies=[Depends(require_api_token)],
)
def list_audits(
    request: Request,
    device: str | None = Query(default=None, min_length=1),
    status: Literal["compliant", "drift", "invalid"] | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> AuditHistoryListResponse:

    if device is not None:
        device = device.strip()

        if not device:
            raise HTTPException(
                status_code=422,
                detail="Device filter must not be blank.",
            )

    records, _ = _read_runs(request, device=device)
    if status is not None:
        records = [r for r in records if r.status == status]

    total = len(records)
    paginated_records = records[offset:offset + limit]

    return AuditHistoryListResponse(
        items=[
            AuditHistoryItem.model_validate(record)
            for record in paginated_records
        ],
        total=total,
        limit=limit,
        offset=offset,
    )

@app.get(
    "/api/v1/audits/{device}/{run_id}",
    response_model=AuditDetailResponse,
    tags=["Audits"],
    dependencies=[Depends(require_api_token)],
)
def get_audit_detail(
    device: str,
    run_id: str,
    request: Request,
) -> AuditDetailResponse:

    matches, _ = _read_runs(request, device=device, run_id=run_id)

    if not matches:
        raise HTTPException(
            status_code=404,
            detail="Audit report not found.",
        )

    return AuditDetailResponse.model_validate(matches[0])

@app.get(
    "/api/v1/devices",
    response_model=DeviceListResponse,
    tags=["Devices"],
    dependencies=[Depends(require_api_token)],
)
def list_devices(request: Request) -> DeviceListResponse:
    devices = load_device_manifest(request)

    items = [
        DeviceResponse.model_validate(device.model_dump())
        for device in devices
    ]

    return DeviceListResponse(
        items=items,
        total=len(items),
    )


@app.get(
    "/api/v1/devices/{device}",
    response_model=DeviceResponse,
    tags=["Devices"],
    dependencies=[Depends(require_api_token)],
)
def get_device(
    device: str,
    request: Request,
) -> DeviceResponse:
    devices = load_device_manifest(request)

    match = next(
        (item for item in devices if item.name == device),
        None,
    )

    if match is None:
        raise HTTPException(
            status_code=404,
            detail="Device not found.",
        )

    return DeviceResponse.model_validate(match.model_dump())



@app.get(
    "/api/v1/backups",
    response_model=BackupListResponse,
    tags=["Backups"],
    dependencies=[Depends(require_api_token)],
)
def list_backups(
    request: Request,
    device: str | None = Query(default=None, min_length=1),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> BackupListResponse:
    if device is not None:
        device = device.strip()
        if not device:
            raise HTTPException(
                status_code=422,
                detail="Device filter must not be blank.",
            )

    default_root = (
        Path(__file__).resolve().parents[2]
        / "backups"
        / "automated"
    )

    backups_root = Path(
        getattr(request.app.state, "backups_root", default_root)
    ).expanduser()

    if backups_root.is_symlink():
        raise HTTPException(
            status_code=500,
            detail="Backup repository is not available.",
        )

    repository = BackupRepository(backups_root)

    try:
        root = backups_root.resolve(strict=True)
    except FileNotFoundError:
        return BackupListResponse(
            items=[], total=0, limit=limit, offset=offset
        )
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to access backup repository.",
        ) from exc

    if not root.is_dir():
        raise HTTPException(
            status_code=500,
            detail="Backup repository must be a directory.",
        )

    items = []

    try:
        device_directories = sorted(
            root.iterdir(),
            key=lambda path: path.name,
        )

        for device_dir in device_directories:
            if device_dir.is_symlink() or not device_dir.is_dir():
                continue

            if device is not None and device_dir.name != device:
                continue

            backup_directories = sorted(
                device_dir.iterdir(),
                key=lambda path: path.name,
            )

            for backup_dir in backup_directories:
                is_symlink = backup_dir.is_symlink()

                if not is_symlink and not backup_dir.is_dir():
                    continue

                backup_id = backup_dir.name
                backup_device = device_dir.name

                backup_type = None
                created_at = None
                file_count = None
                total_size_bytes = None
                integrity_status = "failed"
                verified_files = None

                if not is_symlink:
                    try:
                        verification = repository.verify_backup(
                            backup_dir
                        )

                        manifest = json.loads(
                            (
                                backup_dir / "manifest.json"
                            ).read_text(encoding="utf-8")
                        )

                        metadata = manifest["backup"]
                        files = manifest["files"]

                        if not isinstance(metadata, dict):
                            raise ValueError("Invalid backup metadata.")

                        if not isinstance(files, list):
                            raise ValueError("Invalid backup files.")

                        parsed_type = metadata["backup_type"]

                        if parsed_type not in {
                            "filesystem",
                            "filesystem+runtime",
                        }:
                            raise ValueError("Invalid backup type.")

                        parsed_date = datetime.fromisoformat(
                            metadata["created_at"].replace(
                                "Z", "+00:00"
                            )
                        )

                        if (
                            parsed_date.tzinfo is None
                            or parsed_date.utcoffset() is None
                        ):
                            raise ValueError("Invalid backup timestamp.")

                        sizes = []

                        for entry in files:
                            if not isinstance(entry, dict):
                                raise ValueError("Invalid file entry.")

                            size = entry["size_bytes"]

                            if (
                                not isinstance(size, int)
                                or isinstance(size, bool)
                                or size < 0
                            ):
                                raise ValueError("Invalid file size.")

                            sizes.append(size)

                    except (
                        BackupError,
                        OSError,
                        UnicodeError,
                        json.JSONDecodeError,
                        KeyError,
                        TypeError,
                        ValueError,
                    ):
                        pass
                    else:
                        backup_id = verification.backup_id
                        backup_device = verification.device
                        backup_type = parsed_type
                        created_at = parsed_date
                        file_count = len(files)
                        total_size_bytes = sum(sizes)
                        integrity_status = "verified"
                        verified_files = verification.verified_files

                items.append(
                    BackupItemResponse(
                        backup_id=backup_id,
                        device=backup_device,
                        backup_type=backup_type,
                        created_at=created_at,
                        file_count=file_count,
                        total_size_bytes=total_size_bytes,
                        integrity_status=integrity_status,
                        verified_files=verified_files,
                    )
                )

    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to enumerate backup repository.",
        ) from exc

    items.sort(
        key=lambda item: (
            item.created_at is not None,
            item.created_at.timestamp() if item.created_at else 0,
            item.backup_id,
        ),
        reverse=True,
    )

    total = len(items)

    return BackupListResponse(
        items=items[offset:offset + limit],
        total=total,
        limit=limit,
        offset=offset,
    )
