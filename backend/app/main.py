import json
from datetime import datetime
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, ValidationError

from scripts.config_audit.history import (
    AuditHistoryError,
    AuditHistoryRepository,
)


app = FastAPI(
    title="NetConfig Auditor API",
    description="Network Configuration Auditing and Automation API",
    version="1.0.0",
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
)
def dashboard_summary(request: Request) -> DashboardSummaryResponse:
    repository = get_history_repository(request)

    try:
        records = repository.list_records()
    except AuditHistoryError as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to read audit history.",
        ) from exc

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

    repository = get_history_repository(request)

    try:
        records = repository.list_records(
            device=device,
            status=status,
        )
    except AuditHistoryError as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to read audit history.",
        ) from exc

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
)
def get_audit_detail(
    device: str,
    run_id: str,
    request: Request,
) -> AuditDetailResponse:

    repository = get_history_repository(request)

    try:
        records = repository.list_records(device=device)
    except AuditHistoryError as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to read audit history.",
        ) from exc

    matches = [
        record for record in records
        if record.run_id == run_id
    ]

    if not matches:
        raise HTTPException(
            status_code=404,
            detail="Audit report not found.",
        )

    if len(matches) > 1:
        raise HTTPException(
            status_code=409,
            detail="Audit report identifier is ambiguous.",
        )

    return AuditDetailResponse.model_validate(matches[0])

@app.get(
    "/api/v1/devices",
    response_model=DeviceListResponse,
    tags=["Devices"],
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
