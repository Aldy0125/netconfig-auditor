# NetConfig Auditor

### Network Automation & Infrastructure as Code

**Project 4: Network Automation and Infrastructure as Code**

NetConfig Auditor is a network configuration automation and auditing platform designed to manage, validate, monitor configuration consistency, and maintain network infrastructure through an Infrastructure as Code (IaC) approach.

The project combines Python-based automation, Ansible, FRRouting, Containerlab, FastAPI, and React to provide a structured workflow for network configuration management, compliance auditing, backup and restoration, automated testing, and version control.

The platform is developed as an academic engineering project with an emphasis on reproducibility, configuration integrity, automation safety, and evidence-based network validation.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Project Objectives](#project-objectives)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Overview Dashboard](#overview-dashboard)
- [Technology Stack](#technology-stack)
- [Network Topology](#network-topology)
- [Automatic Network Recovery](#automatic-network-recovery)
- [Repository Structure](#repository-structure)
- [System Requirements](#system-requirements)
- [Installation and Setup](#installation-and-setup)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [Backup API](#backup-api)
- [Core Automation Engine](#core-automation-engine)
- [Backup and Restoration](#backup-and-restoration)
- [Testing](#testing)
- [Security Considerations](#security-considerations)
- [Current Development Status](#current-development-status)
- [Development Roadmap](#development-roadmap)

---

## Project Overview

Network infrastructure requires consistent configuration, reliable validation, and controlled change management.

Manual configuration increases the risk of human error, configuration drift, inconsistent device settings, and difficult recovery procedures.

NetConfig Auditor addresses these challenges through an integrated network automation and auditing workflow.

The system uses a desired-state approach to compare intended network configurations against actual configuration evidence collected from network devices.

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
10. Store historical evidence.

The project focuses on network automation and Infrastructure as Code rather than general-purpose network monitoring.

## Project Objectives

The primary objectives are:

- Automate network device configuration.
- Implement Infrastructure as Code.
- Validate network configuration consistency.
- Detect unauthorized configuration changes.
- Generate auditable configuration reports.
- Implement secure configuration backup and restoration.
- Perform automated network testing.
- Maintain configuration changes through version control.

## Key Features

The project covers six major areas.

### 1. Automated Configuration

Automates network configuration tasks using Python and Ansible.

Capabilities include:

- Automated device access through SSH.
- FRRouting configuration verification.
- Running configuration collection.
- Evidence collection.
- Backup collection.
- Controlled automation workflows.

### 2. Infrastructure as Code

Defines network infrastructure through declarative configuration files.

Components include:

- Containerlab topology definitions.
- Device inventory.
- Ansible inventory.
- Network configuration templates.
- Desired-state configuration.

### 3. Configuration Validation

Validates actual network configurations against the desired state.

Core capabilities:

- Configuration normalization.
- Canonical SHA-256 hashing.
- Configuration comparison.
- Configuration diff generation.
- Drift detection.
- Compliance evaluation.
- JSON audit report generation.
- Audit history management.

### 4. Backup and Restoration

Provides secure configuration backup and recovery capabilities.

Implemented components:

- Filesystem backup.
- Combined filesystem and runtime backup.
- Backup manifest generation.
- SHA-256 checksum generation.
- Backup integrity verification.
- Sandbox configuration restoration.
- Protection against accidental backup overwrites.

### 5. Automated Testing

Supports automated testing of network configuration and infrastructure behavior.

Testing areas include:

- Configuration consistency.
- Configuration validation.
- Drift detection.
- Backup integrity.
- Restoration validation.
- Network performance evaluation.
- Failure and recovery scenarios.

### 6. Version Control

Uses Git and GitHub to manage project source code, network configuration definitions, and implementation history.

Capabilities include:

- Repository management.
- Commit history.
- Change tracking.
- Configuration versioning.
- Source code collaboration.

---

## System Architecture

NetConfig Auditor uses a modular architecture consisting of a frontend, backend, automation engine, network infrastructure, and version control.

### High-Level Architecture

```mermaid
flowchart TB
    USER["Project Team / User"]

    subgraph FRONTEND["Frontend Layer"]
        REACT["React 19"]
        VITE["Vite"]
        CHART["Recharts"]
    end

    subgraph BACKEND["Backend Layer"]
        API["FastAPI REST API"]
        PYDANTIC["Pydantic Validation"]
        SERVICE["API Services"]
    end

    subgraph ENGINE["Core Automation Engine"]
        NORMALIZER["Configuration Normalizer"]
        HASH["Canonical SHA-256"]
        DIFF["Configuration Diff"]
        DRIFT["Drift Detection"]
        COMPLIANCE["Compliance Engine"]
        REPORT["Audit Report Generator"]
        BACKUP["Backup Engine"]
        RESTORE["Restoration Engine"]
    end

    subgraph NETWORK["Network Automation"]
        ANSIBLE["Ansible"]
        SSH["SSH"]
        FRR["FRRouting Routers"]
        LAB["Containerlab"]
    end

    subgraph STORAGE["Data and Evidence"]
        REPORTS["Audit Reports"]
        BACKUPS["Backup Repository"]
        RAW["Raw Network Evidence"]
        MANIFEST["Device Manifest"]
    end

    GIT["Git / GitHub"]

    USER --> REACT
    REACT --> VITE
    VITE --> API
    API --> PYDANTIC
    PYDANTIC --> SERVICE
    SERVICE --> REPORTS
    SERVICE --> MANIFEST

    ANSIBLE --> SSH
    SSH --> FRR
    LAB --> FRR

    FRR --> RAW
    RAW --> NORMALIZER
    NORMALIZER --> HASH
    HASH --> DIFF
    DIFF --> DRIFT
    DRIFT --> COMPLIANCE
    COMPLIANCE --> REPORT
    REPORT --> REPORTS

    BACKUP --> BACKUPS
    BACKUPS --> RESTORE

    GIT --> USER
```

The diagram represents the logical project architecture. Not every component is currently connected through the REST API.

### Configuration Audit Workflow

```mermaid
flowchart TD
    A["Desired Configuration"] --> B["Python / Ansible Automation"]
    B --> C["FRRouting Devices"]
    C --> D["Collect Running Configuration"]
    D --> E["Normalize Configuration"]
    E --> F["Generate SHA-256 Hash"]
    F --> G["Compare Desired and Actual State"]
    G --> H["Detect Configuration Drift"]
    H --> I["Evaluate Compliance"]
    I --> J["Generate Audit Report"]
    J --> K["Store Audit History"]
    K --> L["FastAPI"]
    L --> M["React Dashboard"]
```

---

## Overview Dashboard

The Overview page combines dashboard data from the FastAPI backend.
It uses independent API requests so that one failed request does not
prevent other available dashboard data from being displayed.

### Dashboard Components

| Component | Responsibility |
|---|---|
| `MetricCards.tsx` | Displays total audits, compliant configurations, detected drift, and devices with audit history. |
| `NetworkTopology.tsx` | Presents the declared network device topology and inventory context. |
| `ComplianceSummary.tsx` | Displays historical audit distribution, average compliance score, status counts, and total audits. |
| `RecentAuditResults.tsx` | Displays recent audit records, result status, change count, timestamp, and links to audit details. |
| `DeviceInventory.tsx` | Displays registered devices, management IP addresses, connection status, and infrastructure navigation. |
| `BackupSummary.tsx` | Displays backup metrics, latest backup information, integrity status, and backup history. |

Device Inventory and Backup Summary are implemented as separate
dashboard components. `OverviewPage.tsx` coordinates their data
through the existing device and backup API responses.

### Layout and Navigation

- `MainLayout.tsx` provides the application shell.
- `Sidebar.tsx` provides desktop navigation and the mobile navigation drawer.
- `Topbar.tsx` displays the current workspace title and mobile menu control.
- The mobile navigation drawer opens from the right and closes through
  its close button, overlay, or navigation selection.

### Dashboard Data Sources

The Overview page requests:

- `/api/v1/dashboard/summary`
- `/api/v1/audits`
- `/api/v1/devices`
- `/api/v1/backups`

The page uses `Promise.allSettled()` to handle individual request
failures and displays available data alongside API warnings.

The current dashboard uses declared device inventory data.
It does not claim that declared topology represents verified
live network connectivity.

---

## Technology Stack

### Frontend

| Technology | Version |
|---|---|
| React | 19.3.1 |
| React DOM | 19.3.1 |
| TypeScript | 6.0.3 |
| Vite | 8.4.1 |
| Node.js | 24.22.3 |
| NPM | 11.12.1 |
| Tailwind CSS | 4.3.5 |
| Recharts | 3.11.3 |
| Lucide React | 1.87.0 |
| React Router DOM | 7.18.7 |

### Backend

| Technology | Version |
|---|---|
| Python | 3.14.4 |
| FastAPI | 0.165.0 |
| Uvicorn | 0.55.0 |
| Pydantic | 2.14.4 |
| HTTPX2 | 2.17.0 |

### Network Automation and Infrastructure

| Technology | Version |
|---|---|
| Ubuntu WSL2 | 24.04 |
| Docker Engine | 29.9.1 (verified WSL2 runtime) |
| Ansible Core | 2.21.6 |
| FRRouting | 10.7.1 |
| PyYAML | 6.0.4 |
| Containerlab | 0.83.0 |
| iPerf3 | 3.17.1 |

### Version Control

- Git
- GitHub

---

## Network Topology

The primary laboratory topology consists of three FRRouting routers and two Linux hosts.

```mermaid
flowchart LR
    H1["H1<br/>Linux Host"] --- R1["R1<br/>FRRouting"]
    R1 --- R2["R2<br/>FRRouting"]
    R2 --- R3["R3<br/>FRRouting"]
    R3 --- H2["H2<br/>Linux Host"]
```

### Network Devices

| Device | Type | Management IP |
|---|---|---|
| H1 | Linux Host | 172.20.20.3 |
| R1 | FRRouting | 172.20.20.5 |
| R2 | FRRouting | 172.20.20.6 |
| R3 | FRRouting | 172.20.20.7 |
| H2 | Linux Host | 172.20.20.4 |

### Data-Plane Addressing

| Router | Interface | IPv4 Address |
|---|---|---|
| R1 | eth1 | 10.10.1.1/24 |
| R1 | eth2 | 10.10.12.1/30 |
| R1 | lo | 10.255.0.1/32 |
| R2 | eth1 | 10.10.12.2/30 |
| R2 | eth2 | 10.10.23.1/30 |
| R2 | lo | 10.255.0.2/32 |
| R3 | eth1 | 10.10.23.2/30 |
| R3 | eth2 | 10.10.3.1/24 |
| R3 | lo | 10.255.0.3/32 |

### Routing Protocol

The routers use OSPF with Area 0.

Expected adjacencies:

- R1 to R2.
- R2 to R3.

The target routing workflow includes:

- OSPF neighbor verification.
- OSPF route verification.
- End-to-end connectivity testing.
- Traceroute testing.
- Network performance testing.

**Verified runtime (9 December 2026):** The five-node topology has been successfully deployed using Containerlab 0.83.0 and FRRouting 10.7.1.

Verified results:

- All five nodes (H1, R1, R2, R3, H2) are running.
- All data-plane interfaces have the expected IPv4 addressing.
- OSPF R1-R2 adjacency reached FULL.
- OSPF R2-R3 adjacency reached FULL.
- OSPF routes were installed on all three routers.
- H1-to-H2 ping: 5/5 packets received, 0% packet loss.
- H2-to-H1 ping: 5/5 packets received, 0% packet loss.
- Traceroute in both directions completed through four hops.

The separate smoke-test router uses management IP 172.20.20.2. The primary topology uses management addresses 172.20.20.3 through 172.20.20.7.

---

## Repository Structure

```text
netconfig-auditor/
|
|-- ansible/
|   |-- inventory/
|   |-- playbooks/
|       |-- verify_frr.yml
|       |-- collect_frr_evidence.yml
|       |-- collect_frr_backup.yml
|
|-- backend/
|   |-- app/
|   |   |-- main.py
|   |-- config/
|   |   |-- devices.json
|   |-- tests/
|   |-- requirements.txt
|
|-- backups/
|   |-- automated/
|   |-- smoke-test/
|
|-- configs/
|
|-- data/
|   |-- raw/
|
|-- frontend/
|   |-- public/
|   |-- src/
|   |   |-- components/
|   |   |   |-- dashboard/
|   |   |   |   |-- BackupSummary.tsx
|   |   |   |   |-- ComplianceSummary.tsx
|   |   |   |   |-- DeviceInventory.tsx
|   |   |   |   |-- MetricCards.tsx
|   |   |   |   |-- NetworkTopology.tsx
|   |   |   |   |-- RecentAuditResults.tsx
|   |   |   |-- layout/
|   |   |       |-- Sidebar.tsx
|   |   |       |-- Topbar.tsx
|   |   |-- hooks/
|   |   |-- layouts/
|   |   |   |-- MainLayout.tsx
|   |   |-- pages/
|   |   |   |-- Overview/
|   |   |   |   |-- OverviewPage.tsx
|   |   |   |-- WorkspacePage.tsx
|   |   |-- services/
|   |   |   |-- api.ts
|   |   |-- types/
|   |       |-- api.ts
|   |-- package.json
|   |-- package-lock.json
|
|-- reports/
|   |-- recovery/
|
|-- scripts/
|   |-- config_audit/
|   |-- network/
|       |-- recover_three_node_lab.sh
|
|-- systemd/
|   |-- nca-recovery.service
|
|-- tests/
|   |-- unit/
|
|-- topology/
|   |-- smoke-test/
|   |-- three-node/
|
|-- .gitignore
|-- ansible.cfg.example
```

---

## System Requirements

The primary development environment uses:

- Windows 11.
- Ubuntu 24.04 through WSL2.
- Python 3.14.4 in the verified WSL virtual environment.
- Node.js 24.22.3.
- NPM 11.12.1.

These versions describe the latest verified development environment.

The backend requirements file retains an earlier Python 3.12.3
baseline comment. The latest recorded WSL backend regression run
used Python 3.14.4. Production Python compatibility has not yet
been finalized.
Other contributors should use compatible installed Node.js and Python
versions and verify their local environment before running the project.
- Docker Engine 29.10.1.
- Ansible Core 2.21.6.
- FRRouting 10.7.1.
- Containerlab.
- Visual Studio Code.

The FRRouting container image used by the project is:

```text
quay.io/frrouting/frr:containerlab-10.7.1
```

---

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Aldy0125/netconfig-auditor.git

cd netconfig-auditor
```

### 2. Prepare the Backend Environment

Create the backend virtual environment:

```bash
mkdir -p ~/.venvs

python3.14 -m venv ~/.venvs/netconfig-test
```

Install backend dependencies:

```bash
~/.venvs/netconfig-test/bin/python -m pip install -r backend/requirements.txt
```

### 3. Prepare the Frontend Environment

Verify the frontend runtime:

```bash
node --version
npm --version
```

The latest verified versions are Node.js 24.22.3 and NPM 11.12.1.

Navigate to the frontend directory:

```bash
cd frontend
```

Install the locked dependencies:

```bash
npm ci
```

Return to the project root:

```bash
cd ..
```

### 4. Network Infrastructure

The project uses Docker and Containerlab to manage FRRouting containers.

The topology definition is located at:

```text
topology/three-node/nca-three-node.clab.yml
```

Network automation configurations are located in:

```text
ansible/
configs/
topology/
```

Inspect the existing Docker and Containerlab state before deploying or changing the topology.

Do not destroy existing containers or remove Docker resources without reviewing their current state.

---

## Running the Application

The backend and frontend run independently.

### 1. Start the FastAPI Backend

From the repository root:

```bash
PYTHONPATH=backend ~/.venvs/netconfig-test/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Backend address:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 2. Start the React Frontend

Open a second WSL terminal.

Verify that Node.js 24.22.3 and NPM 11.12.1 are available.

Navigate to the frontend:

```bash
cd /home/aldy_putra_manurung/netconfig-auditor/frontend
```

Start Vite:

```bash
npm run dev
```

Frontend address:

```text
http://localhost:5173/
```

### 3. Application Integration

Vite proxies API requests to FastAPI.

| Request Path | Backend Target |
|---|---|
| `/api` | `http://127.0.0.1:8000` |
| `/health` | `http://127.0.0.1:8000` |

---

## API Documentation

The current FastAPI MVP exposes seven endpoints.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API health check |
| GET | `/api/v1/dashboard/summary` | Dashboard audit summary |
| GET | `/api/v1/audits` | Audit history with filters and pagination |
| GET | `/api/v1/audits/{device}/{run_id}` | Detailed audit report |
| GET | `/api/v1/devices` | Declared device inventory |
| GET | `/api/v1/devices/{device}` | Device configuration details |
| GET | `/api/v1/backups` | Backup inventory with filtering and pagination |

### Dashboard Summary

Example:

```http
GET /api/v1/dashboard/summary
```

Response fields:

- `total_audits`
- `status_counts`
- `average_compliance_score_percent`
- `devices_with_history`
- `latest_audit_at`

### Audit History

Example:

```http
GET /api/v1/audits?limit=5&offset=0
```

Supported filters:

- Device.
- Audit status.
- Pagination.
- Limit and offset.

### Device Inventory

Example:

```http
GET /api/v1/devices
```

Device information includes:

- Device name.
- Device type.
- Management IP.
- Router ID.
- Network interfaces.
- OSPF configuration.
- Connection status.
- Data source.

The current device API uses declared manifest information. It does not yet provide live device connectivity status.

**Note:** The backup listing endpoint is implemented. Backup restoration execution, automated testing execution, and Git repository API endpoints are not yet implemented in the current backend MVP.

---

## Backup API

The backend exposes a backup inventory endpoint:

```http
GET /api/v1/backups
```

Supported query parameters:

| Parameter | Default | Constraints |
|---|---:|---|
| `device` | None | Optional device filter |
| `limit` | 20 | Minimum 1, maximum 100 |
| `offset` | 0 | Minimum 0 |

The response includes:

- Backup items.
- Total matching records.
- Limit and offset.
- Backup ID and device.
- Backup type and creation timestamp.
- File count and total size.
- Integrity status (`verified` or `failed`).
- Number of verified files.

The endpoint reads the automated backup repository and verifies
backup integrity metadata. An empty repository returns an empty
item list. It does not create backup records or execute live
router restoration.

---

## Core Automation Engine

The Core Engine is implemented in Python.

Its major components include:

| Component | Responsibility |
|---|---|
| Configuration Normalizer | Normalize network configuration |
| Canonical Hashing | Generate SHA-256 fingerprints |
| Configuration Diff | Identify configuration differences |
| Drift Detection | Detect configuration drift |
| Compliance Engine | Evaluate configuration compliance |
| Audit Report Generator | Generate JSON audit reports |
| Audit History Repository | Maintain audit records |
| Backup Engine | Create and verify backups |
| Restoration Engine | Restore configuration into a sandbox |
| Approved Remediation | Support controlled configuration remediation |
| Execution Report | Record automation execution results |
| Configuration Validation | Validate configuration inputs |

The Core Engine is designed to preserve configuration integrity and provide reproducible audit evidence.

---

## Backup and Restoration

The project implements a secure filesystem backup repository.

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

The integrity verification process checks:

1. Manifest structure.
2. Backup metadata.
3. File existence.
4. File size.
5. SHA-256 hashes.
6. Checksum manifest consistency.
7. Unexpected files.
8. Symbolic links and unsafe paths.

### Restoration

The restoration engine supports verified configuration restoration into a new sandbox directory.

It protects the original backup repository and prevents accidental overwrites.

Sandbox restoration must be distinguished from restoration directly to an active router.

Live router restoration requires separate execution and recovery verification.

---

## Testing

The project uses Python unittest for automated testing.

### Core Engine Tests

The latest recorded test result:

```text
Ran 334 tests
OK
```

### Backend Tests

The latest recorded backend regression result, verified on
December 8, 2026:

```text
Ran 28 tests
OK
```

This is the latest recorded result, not a claim that the tests
were rerun during every subsequent frontend-only change.

### Backend Test Command

```bash
PYTHONPATH=backend ~/.venvs/netconfig-test/bin/python -m unittest discover -s backend/tests -p 'test_*.py' -v
```

### Core Engine Test Command

```bash
~/.venvs/netconfig-test/bin/python -m unittest discover -s tests -p 'test_*.py' -v
```

### Python Compilation

```bash
~/.venvs/netconfig-test/bin/python -m compileall -q scripts tests
```

### Frontend Lint

From the frontend directory:

```bash
npm run lint
```

### Frontend Production Build

```bash
npm run build
```

The recorded frontend lint and production build results are PASS.

Test results should be rerun after source code changes before being reported as current.

---

## Security Considerations

NetConfig Auditor follows several security principles.

- Do not commit SSH private keys.
- Do not expose credentials or API keys.
- Do not commit local environment secrets.
- Protect backup files and their integrity metadata.
- Reject unsafe backup paths and symbolic links.
- Prevent existing backup overwrites.
- Verify backup integrity before restoration.
- Require approval before controlled remediation.
- Preserve original configuration evidence.
- Do not treat declared devices as connected devices.

The current MVP does not yet implement role-based authentication or authorization.

Authentication and access control remain future development requirements.

---

## Current Development Status

**Last documented update: December 8, 2026**

The following table describes the latest recorded implementation state.

| Component | Status |
|---|---|
| Core Engine | Implemented |
| Configuration Normalization | Implemented |
| Canonical SHA-256 | Implemented |
| Configuration Diff | Implemented |
| Drift Detection | Implemented |
| Compliance Engine | Implemented |
| Audit Report Generator | Implemented |
| Audit History | Implemented |
| Backup Engine | Implemented |
| Backup Integrity Verification | Verified |
| Sandbox Restoration Engine | Implemented |
| FastAPI Backend MVP | Implemented |
| React Overview Dashboard | Implemented |
| Frontend API Integration | Verified |
| Compliance Summary Component | Implemented |
| Recent Audit Results Component | Implemented |
| Device Inventory Component | Implemented |
| Backup Summary Component | Implemented |
| Responsive Mobile Navigation | Implemented |
| Ansible Playbooks | Available |
| Three-Node Data Plane | Recovery Required |
| Multi-Node Automation | Not Yet Verified End-to-End |
| Live Device Connectivity | Not Yet Implemented |
| Backup Listing API | Implemented (GET /api/v1/backups) |
| Automated Testing Dashboard | Not Yet Implemented |
| Git Integration API | Not Yet Implemented |
| Live Network Performance Dashboard | Not Yet Implemented |

### Latest Recorded Audit Snapshot

The backend previously returned:

| Metric | Value |
|---|---:|
| Total Audits | 13 |
| Compliant | 10 |
| Drift | 3 |
| Invalid | 0 |
| Average Compliance Score | 93.41% |
| Devices with Audit History | 1 |

These values represent the recorded audit history at the last verified snapshot, not live network status.

### Latest Backup Verification

Two automated R1 backups passed integrity verification:

| Backup | Verified Files | Result |
|---|---:|---|
| R1-FS-20261130-001 | 3 | PASS |
| R1-FULL-20261130-001 | 5 | PASS |

This verifies backup integrity. It does not establish successful live router restoration.

---

## Development Roadmap

The next development stages are:

### Phase 1: Dashboard Refinement

Completed:

- [x] Modularize Compliance Summary.
- [x] Modularize Recent Audit Results.
- [x] Modularize Device Inventory.
- [x] Modularize Backup Summary.
- [x] Integrate Backup Summary with the backup listing API.
- [x] Implement responsive mobile navigation with a right-side drawer.
- [x] Verify desktop and mobile dashboard layouts.
- [x] Verify frontend lint, TypeScript compilation, and production build.

Remaining:

- [ ] Add Version Control Summary.
- [ ] Add Automated Testing Summary.
- [ ] Continue visual hierarchy and loading/error-state refinement.

### Phase 2: Backend Expansion

- [x] Backup inventory/listing API.
- [x] Backup integrity verification in backup listing.
- [ ] Backup restoration execution API.
- [ ] Live device connectivity API.
- [ ] Network topology runtime API.
- [ ] Automation execution API.
- [ ] Approval workflow API.
- [ ] Testing execution API.
- [ ] Git repository information API.

### Phase 3: Network Recovery

- [x] Recover the three-router data plane using Containerlab.
- [x] Verify network interfaces.
- [x] Verify IP addressing.
- [x] Establish OSPF R1-R2 and R2-R3 adjacencies.
- [x] Verify routing tables and OSPF routes.
- [x] Test bidirectional H1-to-H2 connectivity.
- [x] Run bidirectional traceroute.
- [x] Run initial TCP iPerf3 performance tests.
- [x] Preserve pre-reconciliation and post-reconciliation evidence.
- [x] Verify recovery evidence using SHA-256 manifests.
- [x] Implement network recovery script.
- [x] Integrate recovery with systemd.
- [x] Test manual and systemd recovery execution.
- [x] Enable automatic recovery at system startup.
- [ ] Verify automatic recovery after an actual WSL restart.


### Automatic Network Recovery

NetConfig Auditor provides an automatic recovery mechanism
for its WSL2 and Docker-based network laboratory.

#### Recovery Workflow

1. WSL2 starts with systemd enabled.
2. Docker service becomes available.
3. nca-recovery.service starts after Docker.
4. The recovery script validates the topology.
5. Containerlab reconciles the five-node laboratory.
6. Data-plane interfaces are verified.
7. H1 and H2 IPv4 addresses and static routes are restored.
8. OSPF adjacency is verified.
9. Bidirectional connectivity is tested.

#### Recovery Components

- Recovery script: scripts/network/recover_three_node_lab.sh
- Systemd unit: systemd/nca-recovery.service
- Desired topology: topology/three-node/nca-three-node.clab.yml
- Recovery evidence: reports/recovery/

#### Recovery Management

Manual execution uses:
bash scripts/network/recover_three_node_lab.sh

Service status:
systemctl status nca-recovery.service --no-pager

Service logs:
sudo journalctl -u nca-recovery.service -b --no-pager

Automatic startup status:
systemctl is-enabled nca-recovery.service

#### Verification Status

Manual recovery and systemd service execution have passed.

Verified results:
- Five running containers.
- Four data-plane links.
- Eight IPv4 assignments.
- Two OSPF adjacencies in FULL state.
- Bidirectional H1-to-H2 connectivity.

A recovery service invocation was recorded on
9 December 2026 at 17:59:47 +07.

The same boot's monotonic journal records Docker
starting at 6.228 seconds and the recovery service
starting at 14402.923 seconds.

The recovery service therefore ran approximately
four hours after Docker startup and after
multi-user.target had already become active.

This evidence confirms successful recovery execution
and network restoration, but does not prove that
WSL startup triggered the service.

Actual WSL restart verification remains pending.

The post-boot recovery evidence is preserved in:

`reports/recovery/20261209-post-boot-recovery-175947/`

All nine evidence files passed SHA-256 verification.

### Phase 4: Automated Experiments

- [x] Normal Operation TCP throughput baseline: five forward and five reverse runs.
- [x] Normal Operation UDP jitter and packet-loss measurement: five forward and five reverse runs.
- [ ] High traffic load testing.
- [ ] Configuration drift testing.
- [ ] Network failure testing.
- [ ] Backup and restoration testing.
- [ ] Recovery time measurement.
- [ ] Packet capture and Wireshark analysis.

#### Normal Operation Baseline (9 December 2026)

Test environment:
- H1: 10.10.1.2
- H2: 10.10.3.2
- Routing: OSPF Area 0
- Tool: iPerf3
- Protocol: TCP
- Duration: 10 seconds per run
- Parallel streams: 1
- Repetitions: 5 per direction

| Parameter | H1 to H2 | H2 to H1 |
|---|---:|---:|
| Average throughput | 13.392 Gbit/s | 11.897 Gbit/s |
| Minimum throughput | 12.875 Gbit/s | 11.644 Gbit/s |
| Maximum throughput | 13.764 Gbit/s | 12.071 Gbit/s |
| Average transfer | 16.741 GB | 14.872 GB |
| TCP retransmissions | 157 | 0 |

The directional throughput difference was 1.495 Gbit/s.

The forward tests recorded 157 TCP retransmissions, while the reverse tests recorded none. TCP retransmissions are not a direct measurement of packet loss.

**Measurement limitation:** These results represent a virtualized Containerlab network running on WSL2. They do not represent physical NIC or internet capacity. CPU and memory utilization were not recorded.

Raw JSON evidence and the detailed experiment report are stored in:

`reports/experiments/normal-operation/20261209/`

The directory contains:
- Ten TCP iPerf3 JSON files.
- Ten UDP iPerf3 JSON files in the `udp/` subdirectory.
- The detailed `report.md` experiment report.

#### UDP Baseline Results

UDP test parameters:
- Target bitrate: 100 Mbps.
- Duration: 10 seconds per run.
- Repetitions: 5 per direction.
- Parallel streams: 1.

| Parameter | H1 to H2 | H2 to H1 |
|---|---:|---:|
| Average jitter | 0.042 ms | 0.022 ms |
| Average packet loss | 0.070% | 0.038% |
| Aggregate packet loss | 0.070% | 0.038% |
| Lost datagrams | 46 | 25 |
| Average bitrate | 99.92 Mbps | 99.96 Mbps |

The UDP tests recorded low but non-zero packet loss.
The results describe the virtualized WSL2 laboratory,
not physical network performance.

All 20 raw JSON evidence files were copied into the repository
and verified against their original SHA-256 hashes.

### Phase 5: Final Integration

- Complete workspace implementation.
- Complete frontend and backend integration.
- Verify multi-node automation.
- Complete backup and restoration verification.
- Perform regression testing.
- Prepare technical documentation.
- Prepare academic demonstration.

### Phase 6: Production Readiness and Deployment (Deferred)

Public deployment and custom-domain integration are intentionally
deferred until the application is ready for production.

- [ ] Complete application features and workspace integration.
- [ ] Verify secure backend operation and API access control.
- [ ] Design persistent storage for audit history and backups.
- [ ] Complete end-to-end and recovery testing.
- [ ] Prepare production frontend and backend environments.
- [ ] Connect the custom domain and HTTPS after readiness review.

---

## Project Scope

NetConfig Auditor is developed specifically for:

**Project 4: Network Automation and Infrastructure as Code**

Its primary focus remains:

- Automated Configuration.
- Infrastructure as Code.
- Configuration Validation.
- Backup and Restoration.
- Automated Testing.
- Version Control.

All future development should remain aligned with these six areas.

---

<p align="center">
  <strong>NETCONFIG AUDITOR</strong><br/>
  Network Automation & Infrastructure as Code
  <br/><br/>
  Build. Automate. Validate. Restore. Test. Track.
</p>
