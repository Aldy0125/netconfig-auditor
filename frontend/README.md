# NetConfig Auditor Frontend

React and TypeScript frontend for the NetConfig Auditor network
automation and Infrastructure as Code project.

The frontend provides the Overview Dashboard, network workspace
navigation, audit summaries, device inventory, and backup summaries.

## Technology Stack

| Technology | Verified Version |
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

These versions describe the latest verified development environment.

## Source Structure

```text
src/
|-- components/
|   |-- dashboard/
|   |   |-- BackupSummary.tsx
|   |   |-- ComplianceSummary.tsx
|   |   |-- DeviceInventory.tsx
|   |   |-- MetricCards.tsx
|   |   |-- NetworkTopology.tsx
|   |   |-- RecentAuditResults.tsx
|   |-- layout/
|       |-- Sidebar.tsx
|       |-- Topbar.tsx
|-- hooks/
|-- layouts/
|   |-- MainLayout.tsx
|-- pages/
|   |-- Overview/
|   |   |-- OverviewPage.tsx
|   |-- WorkspacePage.tsx
|-- services/
|   |-- api.ts
|-- types/
    |-- api.ts
```

## Overview Dashboard

`OverviewPage.tsx` coordinates dashboard data loading and combines
the dashboard components.

| Component | Responsibility |
|---|---|
| `MetricCards.tsx` | Audit and device-history metrics |
| `NetworkTopology.tsx` | Declared device topology presentation |
| `ComplianceSummary.tsx` | Historical audit distribution and compliance score |
| `RecentAuditResults.tsx` | Recent audit table and detail navigation |
| `DeviceInventory.tsx` | Registered devices, management IPs, connection status, and infrastructure navigation |
| `BackupSummary.tsx` | Backup metrics, integrity status, and backup history |

`DeviceInventory.tsx` and `BackupSummary.tsx` are separate,
modular dashboard components. `OverviewPage.tsx` coordinates
their data and passes the required props.

Dashboard requests use `Promise.allSettled()` so individual API
failures can be reported without discarding all available results.

## Layout and Navigation

`MainLayout.tsx` composes the sidebar, topbar, page outlet, and footer.

- Desktop uses the persistent left sidebar.
- Mobile uses a hamburger menu.
- The mobile navigation drawer slides in from the right.
- The overlay, close button, and navigation selection close the drawer.
- React Router handles workspace navigation.

## API Integration

API request functions are defined in:

```text
src/services/api.ts
```

The API service (`src/services/api.ts`) defines these request helpers:

| Helper | Endpoint | Purpose |
|---|---|---|
| `getDashboardSummary()` | `/api/v1/dashboard/summary` | Dashboard summary |
| `getAudits()` | `/api/v1/audits` | Audit history |
| `getDevices()` | `/api/v1/devices` | Declared device inventory |
| `getDevice()` | `/api/v1/devices/{device}` | Device detail request helper |
| `getBackups()` | `/api/v1/backups` | Backup inventory |

The Overview page currently loads dashboard summary, audit history,
device inventory, and backup inventory.

The backend also exposes `/health` and an audit detail endpoint.
Dedicated frontend service helpers for those endpoints are not
currently defined in `src/services/api.ts`.

The Vite development server proxies `/api` and `/health` requests
to `http://127.0.0.1:8000`.

This proxy configuration is for local development. It is not a
production API deployment configuration.

## Prerequisites

- Node.js 24.22.3.
- NPM 11.12.1.
- The NetConfig Auditor FastAPI backend for integrated dashboard data.

## Installation

From the frontend directory:

```bash
npm ci
```

## Run Development Server

Start the FastAPI backend in a separate Ubuntu WSL terminal from
the repository root:

```bash
PYTHONPATH=backend \
"$HOME/.venvs/netconfig-test/bin/python" \
-m uvicorn app.main:app \
--host 127.0.0.1 \
--port 8000
```

Start the frontend:

```bash
npm run dev
```

Vite runs at:

```text
http://127.0.0.1:5173/
```

## Quality Checks

Run ESLint:

```bash
npm run lint
```

Run TypeScript compilation and the production build:

```bash
npm run build
```

The build command runs `tsc -b` before Vite generates production
assets.

## Development Notes

- Keep API response types in `src/types/api.ts`.
- Keep HTTP request functions in `src/services/api.ts`.
- Keep dashboard components modular and focused.
- Do not hardcode audit, device, or backup data.
- Preserve loading, empty, and API error states.
- Distinguish declared network inventory from live device status.
- Preserve approval and verification requirements for network changes.

Public deployment, custom-domain integration, and production API
configuration are intentionally deferred until the complete
application passes production-readiness and end-to-end checks.
