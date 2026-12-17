# NetConfig Auditor Frontend

React and TypeScript frontend for the NetConfig Auditor network
automation and Infrastructure as Code project.

The merged Design System V2 provides historical audit-run summaries, declared topology,
controlled experiment comparisons, the separate public baseline and workspace
navigation. Private inventory, backup browsing and execution remain unconnected.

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
|   |   |-- ScenarioComparison.tsx
|   |   |-- ExperimentEvidence.tsx
|   |   |-- NetworkPerformance.tsx
|   |   |-- DataState.tsx
|   |   |-- RecentAuditResults.tsx
|   |-- layout/
|       |-- Sidebar.tsx
|       |-- Topbar.tsx
|-- data/
|   |-- scenarioEvidence.ts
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
| `ScenarioComparison.tsx` | Six metrics and recovery statistics from the published 15 December CSV |
| `ExperimentEvidence.tsx` | Independent public baseline request |
| `NetworkPerformance.tsx` | Baseline directional statistics |

Legacy inventory, backup and recent audit components remain in source but
are not rendered. The two public requests use independent resource states;
invalid responses and timeouts are reported separately. The controlled
experiment snapshot is not live telemetry or an API fallback.

## Layout and Navigation

`MainLayout.tsx` composes the sidebar, topbar, page outlet, and footer.

- Desktop uses the persistent left sidebar.
- Mobile uses a hamburger menu.
- The mobile navigation uses a native modal drawer on the left.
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
| `getPublicDashboardSummary()` | `/api/public/summary?include_counts=true` | Historical unique audit runs |
| `getPublicExperiment()` | `/api/public/experiments/normal-operation` | Recorded baseline |
| `getDashboardSummary()` | `/api/v1/dashboard/summary` | Dashboard summary |
| `getAudits()` | `/api/v1/audits` | Audit history |
| `getDevices()` | `/api/v1/devices` | Declared device inventory |
| `getDevice()` | `/api/v1/devices/{device}` | Device detail request helper |
| `getBackups()` | `/api/v1/backups` | Backup inventory |

The Overview uses only the two public helpers. Private helpers are retained
for future authenticated integration. The bundled statistics originate from
`reports/experiments/three-scenarios/20261215/summary.csv`.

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

## Verify the public dashboard

Run these read-only checks in a Bash terminal. Set `api` to the API origin
used by the frontend you are testing. For local FastAPI, use
`http://127.0.0.1:8000`.

```bash
api=https://api.alldyputra.my.id
curl -fsS --max-time 10 "$api/health"
curl -fsS --max-time 10 "$api/api/public/summary?include_counts=true"
curl -fsS --max-time 10 "$api/api/public/experiments/normal-operation"
```

1. Confirm that the health response reports `ok`. Check both data endpoints
   even if the health check passes. Each dashboard panel loads independently.
2. Compare the audit panel with the summary. The compliant, drift and
   invalid counts should add up to `total_audits`. Each device and run ID
   pair counts once. The optional `report_files` count includes all exports.
   The `evidence_sources` count measures distinct source paths. Two runs
   can reuse the same capture.
3. Read `average_compliance_score_percent` as the mean configuration
   matching score across runs. The chart shows the share of compliant runs
   using `100 * status_counts.compliant / total_audits` when the total is
   positive. In the bundled dataset six of eight runs are compliant (75%).
   The mean configuration match is 92.86%.
4. Compare the experiment date, repetitions per direction and mean TCP
   throughput in Mbps with the performance panel. Forward runs go from
   H1 to H2 and reverse runs go from H2 to H1.

The diagram shows the declared topology. Check the running lab separately
before claiming that router interfaces or OSPF adjacencies are up.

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

The browser regression in `frontend/tests/ui_smoke.py` is run by the
Dashboard Verification workflow. It checks public/private routing, responsive
layout, themes, error states, and controlled experiment statistics against the CSV.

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

## Public deployment preparation

See [V2 release and deployment checklist](../docs/frontend-v2-release.md). The Vercel project must use the `frontend` root, public mode and only the approved public API origin. Do not place backend credentials in VITE_ variables.
