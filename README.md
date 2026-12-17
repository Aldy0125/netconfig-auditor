# NetConfig Auditor

### Network Automation & Infrastructure as Code

**Project 4: Network Automation and Infrastructure as Code**

NetConfig Auditor is a network configuration automation and auditing platform designed to manage, validate, monitor configuration consistency, and maintain network infrastructure through an Infrastructure as Code (IaC) approach.

The platform combines Python, Ansible, FRRouting, Containerlab, FastAPI, and React to support configuration management, compliance auditing, backup integrity verification, network performance experiments, and version control.

Developed as an academic engineering project, NetConfig Auditor emphasizes reproducibility, configuration integrity, automation safety, and evidence-based network validation.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Project Objectives](#project-objectives)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Public Dashboard](#public-dashboard)
- [Network Topology](#network-topology)
- [Network Performance Experiments](#network-performance-experiments)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Installation and Setup](#installation-and-setup)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [API Authentication and Security](#api-authentication-and-security)
- [Cloudflare Tunnel Deployment](#cloudflare-tunnel-deployment)
- [Backup and Restoration](#backup-and-restoration)
- [Testing](#testing)
- [Agent Skills and Browser Tooling](#agent-skills-and-browser-tooling)
- [Current Development Status](#current-development-status)
- [Development Roadmap](#development-roadmap)

---

## Project Overview

Network infrastructure requires consistent configuration, reliable validation, and controlled change management.

Manual configuration increases the risk of human error, configuration drift, inconsistent device settings, and difficult recovery procedures.

NetConfig Auditor addresses these challenges through a desired-state auditing workflow.

The auditing process includes:

1. Define the desired network configuration.
2. Execute network automation.
3. Collect running configuration evidence.
4. Normalize configuration data.
5. Generate canonical SHA-256 hashes.
6. Compare desired and actual configurations.
7. Detect configuration drift.
8. Evaluate compliance.
9. Generate audit reports.
10. Maintain historical evidence.

The platform focuses on network automation and Infrastructure as Code rather than general-purpose network monitoring.

## Project Objectives

- Automate network device configuration.
- Implement Infrastructure as Code.
- Validate network configuration consistency.
- Detect unauthorized configuration changes.
- Generate auditable configuration reports.
- Implement secure configuration backup and restoration.
- Perform automated network testing.
- Maintain configuration changes through version control.

## Key Features

### 1. Automated Configuration

- SSH access for the smoke lab and local Docker access for the three-router lab.
- [Audit and configure R1, R2 and R3 with Ansible](ansible/README.md).
- FRRouting configuration verification.
- Running configuration collection.
- Evidence collection.
- Backup collection.
- Controlled automation workflows using Ansible.

### 2. Infrastructure as Code

- Containerlab topology definitions.
- Device inventory.
- Ansible inventory.
- Network configuration templates.
- Desired-state configuration.

### 3. Configuration Validation

- Configuration normalization.
- Canonical SHA-256 hashing.
- Configuration comparison.
- Configuration diff generation.
- Drift detection.
- Compliance evaluation.
- JSON audit report generation.
- Historical audit management.

### 4. Backup and Restoration

- Filesystem backup.
- Filesystem and runtime backup.
- Backup manifest generation.
- SHA-256 checksum generation.
- Backup integrity verification.
- Sandbox configuration restoration.
- Protection against accidental backup overwrites.

### 5. Automated Network Testing

- Configuration consistency testing.
- Drift detection.
- Backup integrity testing.
- Restoration validation.
- TCP throughput measurement.
- UDP jitter and packet-loss measurement.
- Network failure and recovery experiments.

### 6. Public Dashboard

The React dashboard provides a public-facing interface for displaying:

- Historical compliance summary.
- Audit distribution.
- Network performance results.
- TCP and UDP experiment metrics.
- Network topology context.

Public dashboard data is retrieved through dedicated sanitized API endpoints.

### 7. Version Control

Git and GitHub manage project source code, configuration definitions, and implementation history.

---

## System Architecture

NetConfig Auditor uses a modular architecture consisting of frontend, backend, automation engine, network infrastructure, and data storage.

### High-Level Architecture

```mermaid
flowchart TB
    USER["Public Users / Administrators"]

    subgraph PUBLIC["Public Access Layer"]
        VERCEL["React Dashboard - Vercel"]
    end

    subgraph EDGE["Cloudflare Layer"]
        DNS["Cloudflare DNS"]
        WAF["Cloudflare Security Rules"]
        TUNNEL["Cloudflare Tunnel"]
    end

    subgraph BACKEND["Backend Layer - Ubuntu WSL"]
        API["FastAPI REST API"]
        AUTH["Bearer Authentication"]
        SYSTEMD["systemd Services"]
    end

    subgraph ENGINE["Core Automation Engine"]
        NORMALIZER["Configuration Normalizer"]
        HASH["Canonical SHA-256"]
        DIFF["Configuration Diff"]
        DRIFT["Drift Detection"]
        COMPLIANCE["Compliance Engine"]
        REPORT["Audit Report Generator"]
        BACKUP["Backup Engine"]
    end

    subgraph NETWORK["Network Infrastructure"]
        ANSIBLE["Ansible"]
        LAB["Containerlab"]
        FRR["FRRouting Routers"]
    end

    subgraph STORAGE["Evidence and Storage"]
        REPORTS["Audit Reports"]
        BACKUPS["Backup Repository"]
        EXPERIMENTS["Experiment Evidence"]
    end

    GITHUB["Git / GitHub"]

    USER --> VERCEL
    VERCEL --> DNS
    DNS --> WAF
    WAF --> TUNNEL
    TUNNEL --> API
    SYSTEMD --> API
    API --> AUTH
    AUTH --> REPORTS
    API --> EXPERIMENTS

    ANSIBLE --> FRR
    LAB --> FRR
    FRR --> NORMALIZER
    NORMALIZER --> HASH
    HASH --> DIFF
    DIFF --> DRIFT
    DRIFT --> COMPLIANCE
    COMPLIANCE --> REPORT
    REPORT --> REPORTS
    BACKUP --> BACKUPS

    GITHUB --> VERCEL
```

The diagram represents the logical architecture. Not every project component is currently connected through the REST API.

### Configuration Audit Workflow

```mermaid
flowchart TD
    A["Desired Configuration"] --> B["Python / Ansible Automation"]
    B --> C["FRRouting Devices"]
    C --> D["Collect Running Configuration"]
    D --> E["Normalize Configuration"]
    E --> F["Generate SHA-256"]
    F --> G["Compare Desired and Actual State"]
    G --> H["Detect Configuration Drift"]
    H --> I["Evaluate Compliance"]
    I --> J["Generate Audit Report"]
    J --> K["Store Audit History"]
    K --> L["FastAPI"]
    L --> M["React Dashboard"]
```

### Deployment Architecture

The backend is currently deployed on Ubuntu 24.04 through WSL2.

| Component | Deployment |
|---|---|
| Frontend | Vercel deployment pending |
| Backend | FastAPI on Ubuntu WSL2 |
| Backend process management | systemd |
| Public API hostname | `api.alldyputra.my.id` |
| Public connectivity | Cloudflare Tunnel |
| API security | Bearer Authentication and Cloudflare WAF |
| Source control | GitHub |

The dashboard custom domain is planned as `dashboard.alldyputra.my.id`.

---

## Public Dashboard

The Overview page uses dedicated public API endpoints.

### Dashboard Components

| Component | Responsibility |
|---|---|
| `MetricCards.tsx` | Audit and compliance metrics |
| `NetworkTopology.tsx` | Declared network topology context |
| `ComplianceSummary.tsx` | Historical audit distribution |
| `RecentAuditResults.tsx` | Recent audit information |
| `DeviceInventory.tsx` | Declared device inventory |
| `BackupSummary.tsx` | Backup information |
| `NetworkPerformance.tsx` | TCP and UDP performance metrics |

### Public Data Sources

The Overview page retrieves:

- `/api/public/summary`
- `/api/public/experiments/normal-operation`

Public endpoints return sanitized information rather than raw configuration evidence, device credentials, or private audit records.

The current device inventory represents declared manifest information, not verified live connectivity.

---

## Network Topology

The primary laboratory topology consists of three FRRouting routers and two Linux hosts.

```mermaid
flowchart LR
    H1["H1 - Linux Host"] --- R1["R1 - FRRouting"]
    R1 --- R2["R2 - FRRouting"]
    R2 --- R3["R3 - FRRouting"]
    R3 --- H2["H2 - Linux Host"]
```

### Network Devices

| Device | Type | Management IP |
|---|---|---|
| H1 | Linux Host | 172.20.20.3 |
| R1 | FRRouting | 172.20.20.5 |
| R2 | FRRouting | 172.20.20.6 |
| R3 | FRRouting | 172.20.20.7 |
| H2 | Linux Host | 172.20.20.4 |

### Routing Protocol

The routers use OSPF Area 0.

Expected adjacencies:

- R1 to R2.
- R2 to R3.

### Verified Runtime

The five-node topology was verified using Containerlab 0.83.0 and FRRouting 10.7.1.

Recorded results include:

- Five running nodes.
- Expected data-plane interface addressing.
- OSPF R1-R2 adjacency in FULL state.
- OSPF R2-R3 adjacency in FULL state.
- OSPF routes installed.
- Bidirectional H1-to-H2 connectivity.
- Successful bidirectional traceroute.

---

## Network Performance Experiments

NetConfig Auditor includes a public experiment reporting component.

### Controlled three-scenario experiment

The [15 December report](reports/experiments/three-scenarios/20261215/report.md)
compares normal traffic, high load and post-recovery performance over a
25 Mbps virtual path in each direction. It includes separate recovery
measurements and five trials per scenario. See the
[reproduction guide](tests/integration/PERFORMANCE.md) for the isolated
lab, timing definitions and CSV exporter. This dataset is separate from
the public dashboard baseline below.

Across five rounds (15 scenario runs and 30 directional observations), mean TCP throughput fell from 22.968 Mbps to 4.452 Mbps per direction under high load (80.6% reduction). Mean RTT rose from 0.025 ms to 54.375 ms. In five isolated R2 address-fault trials, mean detection, Ansible execution and bidirectional service recovery times were 0.386 s, 4.608 s and 12.391 s, respectively. These timing intervals overlap and must not be added. All three routers were verified at 21/21 desired entries in each trial. The dashboard on main displays a separate read-only comparison using the published controlled aggregate dataset alongside the original baseline; the public API baseline remains unchanged.

### Normal Operation Baseline

**Experiment date:** 9 December 2026

Environment:

- Virtualized Containerlab network on WSL2.
- Five-node topology.
- OSPF Area 0.
- iPerf3.
- Five repetitions per direction.
- Ten seconds per run.

### TCP Results

| Parameter | H1 to H2 | H2 to H1 |
|---|---:|---:|
| Average throughput | 13.392 Gbps | 11.897 Gbps |
| Minimum throughput | 12.875 Gbps | 11.644 Gbps |
| Maximum throughput | 13.764 Gbps | 12.071 Gbps |
| TCP retransmissions | 157 | 0 |

### UDP Results

Target bitrate: 100 Mbps.

| Parameter | H1 to H2 | H2 to H1 |
|---|---:|---:|
| Average throughput | 99.921 Mbps | 99.956 Mbps |
| Average jitter | 0.042 ms | 0.022 ms |
| Average packet loss | 0.070% | 0.038% |
| Lost packets | 46 | 25 |

The results represent the virtualized WSL2 laboratory environment. They should not be interpreted as physical NIC or internet capacity measurements.

TCP retransmissions are not equivalent to direct packet-loss measurements.

Raw JSON evidence and the detailed experiment report are maintained under:

```text
reports/experiments/normal-operation/20261209/
```

The public experiment API exposes aggregated and sanitized metrics.

---

## Technology Stack

### Frontend

| Technology | Role |
|---|---|
| React | User interface |
| TypeScript | Application development |
| Vite | Frontend development and build |
| Tailwind CSS | Styling |
| Recharts | Data visualization |
| Lucide React | Interface icons |
| React Router | Application navigation |

### Backend

| Technology | Role |
|---|---|
| Python | Backend implementation |
| FastAPI | REST API |
| Uvicorn | ASGI server |
| Pydantic | Data validation |
| HTTPX2 | Test client dependency |

### Network Automation

| Technology | Role |
|---|---|
| Ubuntu WSL2 | Development and runtime environment |
| Docker Engine | Container runtime |
| Containerlab | Network topology |
| FRRouting | Routing implementation |
| Ansible | Network automation |
| iPerf3 | Network performance testing |
| Git / GitHub | Version control |

---

## Repository Structure

```text
netconfig-auditor/
|
|-- .agents/skills/
|-- AGENTS.md
|-- DESIGN.md
|-- docs/
|-- ansible/
|   |-- inventory/
|   |-- playbooks/
|
|-- backend/
|   |-- app/
|   |   |-- main.py
|   |   |-- experiments.py
|   |-- config/
|   |-- tests/
|   |-- requirements.txt
|
|-- configs/
|
|-- data/
|   |-- raw/
|
|-- frontend/
|   |-- src/
|   |   |-- components/
|   |   |-- layouts/
|   |   |-- pages/
|   |   |-- services/
|   |   |-- types/
|   |-- package.json
|
|-- reports/
|   |-- experiments/
|   |-- recovery/
|
|-- scripts/
|   |-- config_audit/
|   |-- network/
|
|-- systemd/
|   |-- nca-recovery.service
|   |-- netconfig-auditor-api.service
|
|-- tests/
|   |-- integration/
|   |-- unit/
|
|-- topology/
|
|-- .gitignore
```

---

## Installation and Setup

### 1. Clone Repository

```bash
git clone https://github.com/Aldy0125/netconfig-auditor.git

cd netconfig-auditor
```

### 2. Prepare Backend Environment

Create a Python virtual environment:

```bash
python3 -m venv .venv

source .venv/bin/activate
```

Install backend dependencies:

```bash
python -m pip install -r backend/requirements.txt
```

### 3. Prepare Frontend Environment

Navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies using the lockfile:

```bash
npm ci
```

Return to the repository root:

```bash
cd ..
```

### 4. Prepare Network Infrastructure

The project uses Docker and Containerlab to manage FRRouting containers.

Topology definitions are maintained under:

```text
topology/
```

Inspect the existing Docker and Containerlab state before deploying or modifying the network.

Do not destroy existing containers or remove Docker resources without reviewing their current state.

For an existing `nca-three-node` lab, run the read-only configuration audit
from the repository root on the Docker host.

```bash
ansible-playbook -i ansible/inventory/three-node.yml ansible/playbooks/configure_three_node.yml
```

See [the Ansible guide](ansible/README.md) for the isolated integration test,
explicit runtime application, evidence paths and limitations.

---

## Running the Application

### 1. Start FastAPI Backend

From the repository root:

```bash
source .venv/bin/activate

python -m uvicorn backend.app.main:app \
  --host 127.0.0.1 \
  --port 8000
```

Backend address:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

Private API authentication requires a configured `NETCONFIG_API_TOKEN`.

### 2. Start React Frontend

Open another terminal:

```bash
cd frontend

npm run dev
```

Frontend address:

```text
http://127.0.0.1:5173/
```

### 3. Frontend API Configuration

For local development, Vite proxies API requests to FastAPI.

For production builds, configure:

```env
VITE_API_BASE_URL=https://api.alldyputra.my.id
VITE_APP_MODE=public
```

These variables belong in the frontend deployment environment.

Never place backend API tokens or Cloudflare Tunnel tokens in frontend environment variables.

---

## API Documentation

The current backend exposes nine GET endpoints.

### Public Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/api/public/summary` | Sanitized dashboard summary |
| GET | `/api/public/experiments/normal-operation` | Aggregated network performance results |

### Private Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/dashboard/summary` | Historical audit summary |
| GET | `/api/v1/audits` | Audit history with filtering and pagination |
| GET | `/api/v1/audits/{device}/{run_id}` | Detailed audit report |
| GET | `/api/v1/devices` | Device inventory |
| GET | `/api/v1/devices/{device}` | Device configuration details |
| GET | `/api/v1/backups` | Backup inventory and integrity metadata |

### Public Dashboard Summary

Example:

```http
GET /api/public/summary
```

Response includes:

- Total audits.
- Compliant, drift, and invalid counts.
- Average compliance score.
- Devices with audit history.
- Latest audit timestamp.

### Public Experiment

Example:

```http
GET /api/public/experiments/normal-operation
```

Response includes:

- Experiment metadata.
- TCP throughput statistics.
- TCP retransmission totals.
- UDP throughput statistics.
- UDP jitter.
- UDP packet-loss statistics.

### Audit History

Example:

```http
GET /api/v1/audits?limit=20&offset=0
```

Supported filters:

- Device.
- Audit status.
- Pagination.

### Backup Inventory

Example:

```http
GET /api/v1/backups?limit=20&offset=0
```

The response includes backup metadata and integrity status.

The endpoint does not execute live router restoration.

---

## API Authentication and Security

NetConfig Auditor separates public dashboard access from administrative API access.

### Bearer Authentication

Private FastAPI endpoints require:

```http
Authorization: Bearer YOUR_API_TOKEN
```

The backend reads its token from the `NETCONFIG_API_TOKEN` environment variable.

Authentication uses constant-time token comparison.

If the authentication configuration is missing, private endpoints fail closed.

### Cloudflare Security Rules

The public API hostname is:

```text
https://api.alldyputra.my.id
```

A Cloudflare WAF custom rule blocks requests matching:

```text
(http.host eq "api.alldyputra.my.id" and
 starts_with(http.request.uri.path, "/api/v1/"))
```

The action is `Block`.

This prevents public access to private API routes through the API hostname.

### Secret Management

- API tokens are stored outside the Git repository.
- Cloudflare Tunnel credentials are stored separately.
- Local environment files are excluded from Git.
- Credentials must never be embedded in frontend source code.
- Raw configuration evidence and sensitive backup files must not be exposed through public endpoints.

The current public deployment uses Cloudflare WAF blocking for private API paths. Cloudflare Access identity authentication is not enabled.

Administrative API access is currently intended for local access from the Ubuntu WSL environment.

---

## Cloudflare Tunnel Deployment

The backend is exposed through Cloudflare Tunnel without directly opening port 8000 to the public internet.

### Public API

```text
https://api.alldyputra.my.id
```

### Local Backend Service

```text
http://127.0.0.1:8000
```

### systemd Services

FastAPI service:

```text
netconfig-auditor-api.service
```

Cloudflare Tunnel service:

```text
cloudflared-netconfig.service
```

Check service status:

```bash
systemctl status netconfig-auditor-api.service

sudo systemctl status cloudflared-netconfig.service
```

Check logs:

```bash
sudo journalctl -u netconfig-auditor-api.service -n 50 --no-pager

sudo journalctl -u cloudflared-netconfig.service -n 50 --no-pager
```

The tunnel connector forwards requests to the local FastAPI service.

The backend remains bound to localhost.

### Public API Verification

```bash
curl -i https://api.alldyputra.my.id/health

curl -i https://api.alldyputra.my.id/api/public/summary

curl -i https://api.alldyputra.my.id/api/public/experiments/normal-operation
```

Private API protection verification:

```bash
curl -i https://api.alldyputra.my.id/api/v1/devices
```

Expected result: HTTP 403 from the Cloudflare security rule.

### Deployment Limitation

The backend currently runs on a Windows host through WSL2.

Public API availability therefore depends on:

- Windows being operational.
- WSL2 running.
- systemd services running.
- Internet connectivity.
- Cloudflare Tunnel connectivity.

This deployment is not equivalent to an independently hosted 24/7 production server.

---

## Backup and Restoration

The project implements a filesystem backup repository.

The [Ansible recovery guide](ansible/README.md#back-up-r1-r2-and-r3)
covers collecting one verified backup set from the live routers and replaying
the saved runtime on isolated FRR containers. See the
[five-trial recovery report](reports/experiments/three-node-restore/20261215/report.md)
for measurements and test limits.

The 15 December experiment verified 15/15 backup files by SHA-256, restored 9/9 startup files to temporary directories and achieved 15/15 exact runtime matches across five three-router recovery trials. Mean batch recovery time was 6.205 s. This measures isolated configuration replay, not live traffic recovery or OSPF convergence. The active lab was read only.

### Backup Types

**Filesystem Backup**

Stores:

- `config/daemons`
- `config/frr.conf`
- `config/vtysh.conf`

**Filesystem + Runtime Backup**

Stores filesystem configuration and runtime evidence:

- `config/daemons`
- `config/frr.conf`
- `config/vtysh.conf`
- `runtime/running-config.txt`
- `runtime/version.txt`

### Backup Integrity

Each automated backup contains:

```text
backup-id/
|
|-- config/
|-- runtime/
|-- manifest.json
|-- SHA256SUMS
```

Integrity verification checks:

1. Manifest structure.
2. Backup metadata.
3. File existence.
4. File size.
5. SHA-256 hashes.
6. Checksum consistency.
7. Unexpected files.
8. Symbolic links and unsafe paths.

Sandbox restoration must be distinguished from restoration directly to an active router.

---

## Testing

The project uses Python `unittest` for automated tests.

### Latest Backend Regression Tests

Verified on 10 December 2026:

```text
Ran 36 tests

OK
```

The backend test suite includes:

- Audit detail API.
- Audit history API.
- API authentication.
- Backup API.
- Dashboard summary.
- Device API.
- Health endpoint.
- Public experiment API.

### Audit History Unit Tests

```text
Ran 9 tests

OK
```

### Backend Test Commands

```bash
source .venv/bin/activate

python -m unittest discover -s backend/tests -v
```

Core history tests:

```bash
python -m unittest tests.unit.test_history -v
```

### Frontend TypeScript Check

```bash
cd frontend

npx tsc -b
```

### Frontend Production Build

```bash
npm run build
```

The latest verified TypeScript check and Vite production build passed.

The production build currently reports a bundle-size warning for a JavaScript chunk larger than 500 kB. Build optimization and code splitting remain potential improvements.

An offline regression test for the published traffic, recovery and summary CSVs was added on 16 December (`tests/unit/test_experiment_report.py`). Run it from the repository root:

```bash
python -m unittest discover -s tests/unit -p 'test_experiment_report.py' -v
```

Test results should be rerun after subsequent source changes. The counts above are historical, not a fresh regression result.

---

## Agent Skills and Browser Tooling

Eight additional project-authored engineering skills cover networking, IaC, GitHub workflows, README auditing, security, backend engineering, academic research and skill maintenance. See the [skill inventory](docs/agent-skills.md) for scope and boundaries. These instructions do not install tools or grant permissions.

The main branch includes [agent instructions](AGENTS.md), [skill routing and inventory](docs/agent-skills.md), and a [design specification](DESIGN.md). Skills cover Anti-Slop quality checks, React best practices, frontend development, network dashboard semantics and Playwright browser workflows. The Engineering Audit Console redesign ([PR #2](https://github.com/Aldy0125/netconfig-auditor/pull/2)) is now refined by the six-reference Design System V2 ([PR #3](https://github.com/Aldy0125/netconfig-auditor/pull/3)). V2 passed both CI workflows with 413 Python tests and Chromium verification; actual desktop/mobile screenshots were reviewed. See [design references](docs/design-references/README.md) and [deployment checklist](docs/frontend-v2-release.md). Production deployment remains pending.

The [browser setup guide](docs/playwright-setup.md) documents isolated tooling. On 17 December 2026, Windows checks verified Python Playwright 1.66.0 with Chromium and CLI 0.1.26 with a headless Edge session. These Windows checks are tooling readiness checks. Separately, the 17 December GitHub Actions verification of `275c5bc` passed 38 backend tests, 375 unit tests, ESLint, public/private builds and Chromium browser regression in both push and PR workflows. See [verification evidence](https://github.com/Aldy0125/netconfig-auditor/actions/runs/50031889604) and [the merge record](https://github.com/Aldy0125/netconfig-auditor/pull/2). This does not establish production deployment or live device readiness.

---

## Current Development Status

**Documentation status: 17 December 2026**

Deployment and earlier regression statuses below are retained from the previous verified snapshot unless explicitly updated; they are not live availability checks.

| Component | Status |
|---|---|
| Core Automation Engine | Implemented |
| Configuration Normalization | Implemented |
| Canonical SHA-256 | Implemented |
| Configuration Diff | Implemented |
| Drift Detection | Implemented |
| Compliance Engine | Implemented |
| Audit History | Implemented |
| Backup Engine | Implemented |
| Backup Integrity Verification | Implemented and tested |
| Sandbox Restoration | Implemented |
| FastAPI Backend | Implemented |
| Bearer Authentication | Implemented and tested |
| Public Experiment API | Implemented and tested |
| React Overview Dashboard | Redesign merged and verified in CI |
| Network Performance Dashboard | Baseline and controlled experiment comparisons verified in CI |
| Public API Integration | Verified |
| Cloudflare DNS | Configured |
| Cloudflare Tunnel | Connected |
| API HTTPS Domain | Live |
| Cloudflare WAF Private API Rule | Active and verified |
| FastAPI systemd Service | Active |
| Cloudflared systemd Service | Active |
| GitHub Integration | Connected |
| Vercel Frontend Deployment | Pending |
| Dashboard Custom Domain | Pending |
| Live Device Connectivity | Not yet implemented |
| Automated Testing Execution API | Not yet implemented |
| Git Integration API | Not yet implemented |
| Three-router Ansible configuration and read-back | Implemented and verified in isolated lab |
| Controlled traffic and fault recovery experiments | Five rounds documented |
| Three-router backup and runtime restoration | Five isolated trials documented |
| Offline experiment CSV regression test | Passed in the 17 December 2026 verification |
| Agent Skills and routing | Integrated on main |
| Browser tooling | Chromium frontend regression passed on the verified redesign; production and physical-device tests pending |
| Full Six-Workspace Integration | In progress |

### Audit runs and evidence

An audit run is identified by the pair `(device, run_id)`. The history list,
detail API and dashboard resolve compatible exports before filtering by
status or paginating. The repository still retains each original file.
When exports agree, prefer schema 1.1, then available evidence integrity,
the newest export time and finally the lexicographically last report path.
The latest audit time refers to the selected report's generation time.

Conflicting inputs, digests, outcomes or change details under the same
identity produce HTTP 409 for affected queries. Inspect the original files
before deciding how to resolve the conflict. Distinct run IDs stay separate
even if a capture was analysed more than once. The number of evidence paths
is informational and cannot establish independent measurements.

From the repository root, compare the two views without editing reports.

```bash
python -m scripts.config_audit.cli history list
python -m scripts.config_audit.cli history list --all-versions
```

The public endpoint `/api/public/summary?include_counts=true` adds
`report_files` and `evidence_sources` as counts only. The default response
keeps its existing fields. The following snapshot covers the bundled
smoke and integration reports through 2 December 2026.

| Metric | Value |
|---|---:|
| Report files | 13 |
| Audit runs | 8 |
| Distinct evidence paths | 6 |
| Compliant | 6 |
| Drift | 2 |
| Invalid | 0 |
| Compliant share | 75% |
| Average Compliance Score | 92.86% |
| Devices with Audit History | 1 |

All eight runs concern R1. Both drift runs reference one captured input.
The dashboard's percentage of compliant runs and mean configuration match
answer different questions. Neither measures current router availability.

### FRR comparison policy

The three-node targets declare `domainname localdomain` explicitly. Missing
or changed domain names remain visible. In the single default OSPF instance,
the normalizer maps `passive-interface NAME` to `ip ospf passive` at the end
of the matching interface, preserving its original line number. It keeps
other command ordering intact. Ambiguous scopes, overrides, address-specific
forms and duplicate flags retain literal comparisons. Raw evidence and
archived reports are never rewritten. Recompute canonical hashes for new
comparisons involving legacy passive-interface syntax.

Verify the three archived FRR snapshots and negative controls locally.

```bash
python -m unittest discover -s tests/unit -p 'test_ospf_normalization.py' -v
```

---

## Development Roadmap

### Phase 1: Dashboard and API Foundation

- [x] Modular dashboard components.
- [x] Compliance summary.
- [x] Recent audit results.
- [x] Device inventory.
- [x] Backup summary.
- [x] Network performance dashboard.
- [x] Public API integration.
- [x] Responsive navigation.
- [x] Frontend production build.

### Phase 2: Backend Security and Public API

- [x] Public dashboard summary endpoint.
- [x] Public experiment endpoint.
- [x] Bearer authentication.
- [x] Authentication regression tests.
- [x] Cloudflare Tunnel integration.
- [x] HTTPS API hostname.
- [x] Cloudflare WAF private API blocking.
- [x] FastAPI systemd service.

### Phase 3: Production Frontend Deployment

- [ ] Connect GitHub repository to Vercel.
- [ ] Configure production environment variables.
- [ ] Deploy React frontend.
- [ ] Configure `dashboard.alldyputra.my.id`.
- [ ] Verify frontend-to-backend communication.
- [ ] Complete production security testing.

### Phase 4: Backend Expansion

- [ ] Backup restoration execution API.
- [ ] Live device connectivity API.
- [ ] Network topology runtime API.
- [ ] Automation execution API.
- [ ] Approval workflow API.
- [ ] Testing execution API.
- [ ] Git repository information API.

### Phase 5: Automated Network Experiments

- [x] Normal operation TCP baseline.
- [x] Normal operation UDP baseline.
- [x] Preserve raw experiment evidence.
- [x] High traffic load testing (isolated shaped lab).
- [x] Configuration drift testing (controlled FRR configuration faults).
- [x] Network failure testing (isolated R2 address fault).
- [x] Backup and restoration testing (isolated three-router replay).
- [x] Recovery time measurement (configuration replay and service recovery measured separately).
- [ ] Packet capture and Wireshark analysis.

### Phase 6: Full Project Integration

- [ ] Complete six workspace integration.
- [ ] Complete frontend and backend workflows.
- [x] Verify multi-node automation in the isolated three-router lab.
- [x] Verify isolated backup integrity and runtime restoration.
- [ ] Validate remaining integrated application and operational recovery workflows.
- [ ] Verify automatic recovery after an actual WSL restart.
- [ ] Complete regression testing.
- [ ] Finalize technical documentation.
- [ ] Prepare academic demonstration.

---

## Project Scope

NetConfig Auditor is developed specifically for:

**Project 4: Network Automation and Infrastructure as Code**

Its six primary development areas are:

1. Automated Configuration.
2. Infrastructure as Code.
3. Configuration Validation.
4. Backup and Restoration.
5. Automated Testing.
6. Version Control.

All future development should remain aligned with these areas.

---

<p align="center">
  <strong>NETCONFIG AUDITOR</strong><br/>
  Network Automation & Infrastructure as Code
  <br/><br/>
  Build. Automate. Validate. Restore. Test. Track.
</p>
