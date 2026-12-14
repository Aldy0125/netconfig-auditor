# NetConfig Auditor Frontend

React and TypeScript frontend for the NetConfig Auditor network
automation and Infrastructure as Code project.

The frontend provides historical audit report summaries, declared topology,
recorded network experiment evidence, and private workspace navigation.
Device inventory and backup browsing are not connected to the current UI.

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
|   |   |-- DataState.tsx
|   |   |-- ComplianceSummary.tsx
|   |   |-- ExperimentEvidence.tsx
|   |   |-- MetricCards.tsx
|   |   |-- NetworkPerformance.tsx
|   |   |-- NetworkTopology.tsx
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
|   |-- publicResponse.ts
|-- utils/
|   |-- formatDate.ts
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
| `ExperimentEvidence.tsx` | Independent public experiment loading |
| `NetworkPerformance.tsx` | Recorded TCP and UDP measurements and methodology |
| `DataState.tsx` | Loading, empty and error feedback with Retry |

The source tree above lists active components. Historical inventory, backup and audit table components remain in the repository but are not rendered. Dependency and dead-code cleanup is deferred.

The two public requests load independently through `useResource`.
Malformed responses and requests exceeding ten seconds enter the error
state, rather than being presented as empty data.

## Layout and Navigation

`MainLayout.tsx` composes the sidebar, topbar, page outlet, and footer.

- Desktop uses the persistent left sidebar.
- Mobile uses a hamburger menu.
- Mobile and touch-only layouts use a labeled drawer on the left.
- The desktop rail adapts to width until a manual preference is chosen.
- Compact links show labels on hover and keyboard focus.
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
| `getPublicDashboardSummary()` | `/api/public/summary` | Historical report counts and score |
| `getPublicExperiment()` | `/api/public/experiments/normal-operation` | Recorded experiment summary |
| `getDashboardSummary()` | `/api/v1/dashboard/summary` | Dashboard summary |
| `getAudits()` | `/api/v1/audits` | Audit history |
| `getDevices()` | `/api/v1/devices` | Declared device inventory |
| `getDevice()` | `/api/v1/devices/{device}` | Device detail request helper |
| `getBackups()` | `/api/v1/backups` | Backup inventory |

Only the two public helpers are used by the current Overview. The private
helpers are retained for future authenticated integration, not called by
the current UI.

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
