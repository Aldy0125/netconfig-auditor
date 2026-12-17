---
name: network-dashboard
description: Domain-specific engineering guidance for the NetConfig Auditor dashboard. Use when building, reviewing, or changing dashboard features that display network topology, FRR/OSPF devices, configuration audits, compliance, configuration drift, backups, or recorded TCP/UDP experiment evidence. Do not use for unrelated generic React tasks.
---

# NetConfig Auditor — Network Dashboard

## Mission

Build dashboard features that faithfully represent the actual NetConfig Auditor system and its evidence. The dashboard is an engineering audit console, not a generic live-network monitoring product.

This skill is the domain layer. Combine it with:
- `AGENTS.md` for project-wide rules.
- `DESIGN.md` for the approved visual system and evidence boundaries.
- `react-best-practices` for React implementation/performance work.
- `frontend-app-builder` only for a new app, major UI build, or explicitly requested full redesign.
- Relevant Anti-Slop skills for UI/copy/accessibility/responsive work.
- `playwright-cli` for browser-based verification when the CLI and browser runtime are actually available.

Do not load every companion skill automatically. Select only what the task needs.

## Product and architecture facts

NetConfig Auditor is a network configuration automation and auditing platform built around desired-state validation, evidence collection, configuration normalization, canonical SHA-256 hashing, diffing, drift detection, compliance evaluation, report history, backup integrity, and network performance experiments.

Known architecture:
- Frontend: React 19 + TypeScript + Vite 8; React Router; Tailwind CSS 4; Lucide React; Recharts is installed.
- Backend: FastAPI + Pydantic, served by Uvicorn.
- Automation: Ansible.
- Lab: Containerlab with FRRouting routers and Linux hosts.
- Experiment tooling: iPerf3.
- Backend runtime/deployment documented as Ubuntu WSL2, systemd and Cloudflare Tunnel.
- API authentication: private API routes use Bearer authentication; public endpoints have a deliberately limited sanitized response.

Before implementation, verify these facts against the current branch files. Repository state can evolve; do not assume this skill overrides source code.

## Additional evidence on main

Three-scenario measurements are under `reports/experiments/three-scenarios/20261215/`. Runtime recovery uses `scripts/network/three_node_backup.py` and the Ansible playbooks. The normal-operation public API still serves the 9 December baseline. Read `tests/integration/PERFORMANCE.md` for the newer methodology. The redesigned useResource hook is not present on main.

## Canonical source map

Inspect the relevant source before changing behavior. Prefer these files as sources of truth:

| Domain | Source files |
| --- | --- |
| API routes, auth, response models, public/private boundary | `backend/app/main.py` |
| Recorded experiment validation and aggregation | `backend/app/experiments.py` |
| Device manifest and declared device data | `backend/config/devices.json` |
| Frontend API client | `frontend/src/services/api.ts` |
| Frontend API contracts | `frontend/src/types/api.ts` |
| Dashboard page composition | `frontend/src/pages/Overview/OverviewPage.tsx` |
| Declared topology visualization | `frontend/src/components/dashboard/NetworkTopology.tsx` |
| Performance evidence visualization | `frontend/src/components/dashboard/NetworkPerformance.tsx` |
| Backup summary visualization | `frontend/src/components/dashboard/BackupSummary.tsx` |
| Audit normalization and data models | `scripts/config_audit/models.py`, `normalizer.py` |
| Drift detection and comparison | `scripts/config_audit/drift_detector.py`, `diff_engine.py` |
| Compliance scoring | `scripts/config_audit/compliance.py` |
| Audit history parsing | `scripts/config_audit/history.py` |
| Backup format and integrity verification | `scripts/config_audit/backup.py` |
| Sandbox restore behavior | `scripts/config_audit/restore.py` |
| Lab topology declaration | `topology/three-node/nca-three-node.clab.yml` |
| Desired FRR configurations | `configs/desired/three-node/<device>/frr.conf` |
| Automation playbooks | `ansible/playbooks/` |
| Raw and aggregated experiment evidence | `reports/experiments/normal-operation/20261209/` |
| Backend API regression tests | `backend/tests/` |
| Frontend scripts | `frontend/package.json` |

If a file listed above does not exist on the active branch, search the repository and update your understanding rather than fabricating a replacement.

## Current API contract

The current FastAPI application declares these GET routes:

### Public, sanitized routes
- `GET /health`: service health response.
- `GET /api/public/summary`: explicitly allowlisted summary only. It exposes unique audit run count, status counts, average compliance score, devices with history, and latest audit timestamp. It does not expose device identifiers, config hashes, report paths, or raw audit records.
- `GET /api/public/experiments/normal-operation`: validated and aggregated TCP/UDP experiment metrics. The loader verifies the SHA256SUMS manifest before returning metrics.

### Private, Bearer-authenticated routes
- `GET /api/v1/dashboard/summary`: historical audit aggregates.
- `GET /api/v1/audits`: paginated audit history; optional device/status filters.
- `GET /api/v1/audits/{device}/{run_id}`: audit detail including changes.
- `GET /api/v1/devices`: declared device manifest.
- `GET /api/v1/devices/{device}`: one declared device.
- `GET /api/v1/backups`: paginated backup metadata and integrity status; optional device filter.

The private API requires `NETCONFIG_API_TOKEN` and returns 503 when the server-side token is not configured, 401 for missing/invalid credentials. Do not place this token in Vite variables, browser code, local storage, query strings, or client-visible configuration.

The current Overview design deliberately uses only the two public endpoints:
- `/api/public/summary`
- `/api/public/experiments/normal-operation`

Do not switch the public Overview to private routes or expose private API data without an explicitly designed and reviewed authentication flow.

## Network topology semantics

The declared lab is a five-node linear path:

`H1 — R1 — R2 — R3 — H2`

- H1 and H2 are Linux hosts.
- R1, R2, R3 are FRRouting routers.
- Router-to-router links are R1–R2 and R2–R3.
- The router routing protocol is OSPF Area 0.
- The device manifest describes R1, R2, and R3 with management IPs 172.20.20.5, .6, and .7 respectively.
- H1/H2 management addresses in the Containerlab topology are 172.20.20.3 and .4.
- Data-plane host networks are 10.10.1.0/24 and 10.10.3.0/24; router interconnects use 10.10.12.0/30 and 10.10.23.0/30.
- The Containerlab topology file is `topology/three-node/nca-three-node.clab.yml`.

Important distinction:
- The topology diagram is a declared design view.
- `/api/v1/devices` returns `connection_status: "unknown"` and `data_source: "declared_manifest"`.
- Neither the manifest nor the current Overview API verifies live interface state, ping reachability, OSPF adjacency, or current routing tables.
- Never color a node/link as online, healthy, failed, or OSPF-established unless a separate runtime evidence source actually supplies that fact.
- Use wording such as "Declared topology", "Design view", and "not live-verified" when appropriate.

The repository README documents historical runtime verification of the five-node lab and OSPF adjacencies. Treat that as a documented past verification, not a guarantee about the current runtime.

## Audit, drift, and compliance semantics

- An audit report is a historical evidence artifact; it is not a live monitoring sample.
- Status values are `compliant`, `drift`, and `invalid`.
- Configuration comparison uses normalized FRR configuration entries with hierarchical paths and commands.
- Canonical SHA-256 hashes identify normalized desired and actual configuration content.
- Drift changes are classified as `added`, `removed`, and `modified`.
- Compliance score formula in `scripts/config_audit/compliance.py`:

  `exact_matches / max(desired_entries, actual_entries) * 100`

- The denominator includes extra actual entries, so added commands can reduce the score.
- Empty desired and actual configurations are rejected as not meaningful for compliance evaluation.
- Dashboard total_audits counts unique (device, run_id) pairs. The include_counts=true query adds report_files and evidence_sources. Preserve these separate meanings. Conflicting exports for one run can produce HTTP 409.
- Average compliance score is the arithmetic mean of report scores; it is not the percentage of compliant reports and not a live health score.
- A device with history means at least one historical audit report exists for that device; it does not mean the device is reachable now.

When showing audit detail, preserve the meaning of the report's evidence source, generated timestamp, hashes, entry counts, and change counts. Do not infer a cause, actor, authorization, or severity from a diff alone.

## Backup and restoration semantics

Backup implementation is in `scripts/config_audit/backup.py`:
- Supported backup types: `filesystem` and `filesystem+runtime`.
- Config files include FRR files such as `daemons`, `frr.conf`, and `vtysh.conf`.
- Optional runtime evidence includes `running-config.txt` and `version.txt`.
- Each backup includes a manifest and SHA-256 checksums.
- Verification checks schema, backup/device identity, file list, file sizes, file hashes, checksum manifest, and rejects symlinks/unexpected files.
- Backup integrity status in the API is `verified` or `failed`.

Restoration in `scripts/config_audit/restore.py` is sandbox-only:
- It verifies the backup before restore.
- It restores configuration files into a new target directory.
- It refuses an existing target and prevents target overlap with the backup repository.
- It does not apply a configuration to a live router.

Dashboard safety:
- A verified backup means stored backup integrity passed; it does not prove that a restore was executed or that a router is recoverable.
- Never present a "Restore to device" or "Apply configuration" control unless a separately implemented, authorized, reviewed workflow exists.
- Do not expose backup file contents, raw FRR configs, secrets, or internal filesystem paths in public responses.

## Network performance experiment semantics

The current public experiment is:
- Name: `normal-operation`.
- Date: `2026-12-09`.
- Environment: virtualized Containerlab network on WSL2.
- Topology label: `H1-R1-R2-R3-H2`.
- Duration: 10 seconds per run.
- Repetitions: 5 per direction.
- Directions: forward (H1 to H2) and reverse (H2 to H1).
- Protocols: TCP and UDP.

Metrics:
- Throughput is reported in Mbps after converting iPerf3 bits/s.
- TCP includes total retransmissions.
- UDP includes jitter (ms), packet loss (%), lost packets, and reported packet totals.
- Each direction's summary includes mean, sample standard deviation, min, and max.
- UDP uses the configured sending rate; it is not a maximum-capacity test.
- UDP mean packet loss is averaged per run; do not recompute it from aggregate packet totals and claim the same statistic.
- TCP retransmissions are not equivalent to direct packet-loss measurements.
- The WSL2 virtualized lab results are not physical NIC, production network, or internet capacity measurements.
- Differences between directions are descriptive unless a valid statistical analysis is separately implemented. Do not claim statistical significance.

The experiment loader validates numerical values, enforces five repetitions, verifies the complete expected evidence set, and checks SHA-256 checksums before serving data. Treat integrity failure or unavailable evidence as an error state, not as zero-valued metrics.

## Dashboard implementation rules

1. Read `DESIGN.md` before changing UI. It is the approved Engineering Audit Console direction, with light/dark themes and evidence-first hierarchy.
2. Inspect the existing component, API client, type definitions, and backend response model before adding a metric or changing a label.
3. Reuse the existing data layer: API requests in `frontend/src/services/api.ts`, response types in `frontend/src/types/api.ts`, resource lifecycle patterns in the current components, and existing dashboard components.
4. Preserve independent loading/error/empty/success states. A failed API request must not look like a successful empty result or a zero.
5. Do not use hard-coded demonstration metrics, random values, placeholder online states, synthetic topology health, or fabricated audit history.
6. Do not calculate new aggregates in the UI when the backend contract already defines the authoritative calculation. If a new aggregate is needed, specify and test its semantics at the appropriate layer.
7. Display units and context with every metric. Use clear labels for Mbps, ms, percent, packets, files, bytes, timestamps, and repetition counts.
8. For comparisons, disclose the comparison scale and what the bars mean. A full bar must not imply 100% utilization unless the source metric is actually utilization.
9. Keep declared configuration separate from observed/runtime evidence. Label data source and evidence freshness where relevant.
10. Keep private and public data boundaries intact. Public UI must only consume public sanitized endpoints.
11. Do not add buttons or actions for audit execution, backup creation, restore, remediation, configuration push, or live network testing unless a working backend workflow and authorization policy already exist.
12. Treat destructive or network-affecting actions as out of scope for ordinary dashboard presentation changes. Never run Containerlab deploy/destroy, Ansible against devices, FRR configuration changes, backup deletion, or restore commands without explicit user authorization and a reviewed execution plan.
13. Preserve API compatibility. If a response contract must change, update backend models, frontend types, validation, tests, and docs together.
14. Avoid logging tokens, raw configurations, private audit records, or backup contents.
15. Do not claim current runtime health from repository declarations or historical reports.

## Suggested workflow for each task

1. Identify the requested user outcome and the affected dashboard surface.
2. Read `AGENTS.md`, `DESIGN.md`, this skill, and only the relevant companion skills.
3. Inspect the actual implementation and current API response contract. Search the repository if a mapped file changed.
4. Trace each displayed value to its source: backend model, manifest, report, checksum-verified experiment evidence, or explicit derived calculation.
5. Decide whether the data is declared, historical, aggregated, or live-observed. Label it accurately.
6. Implement the smallest scoped change in existing architecture.
7. Update TypeScript types and runtime validation if the response shape changes.
8. Add/update backend and frontend tests for data semantics, privacy boundaries, loading/error/empty cases, and regressions.
9. Run available lint/build/tests. For browser checks, first verify Playwright CLI and browser availability.
10. Report exactly what changed, what tests ran, and what remains unverified.

## Verification checklist

- [ ] Every metric traces to a real source or explicitly documented formula.
- [ ] Declared topology is not described as live connectivity.
- [ ] Historical audits are not described as live device status.
- [ ] Compliance score is not confused with compliant-report percentage.
- [ ] Backup integrity is not confused with successful live restoration.
- [ ] TCP retransmissions are not called packet loss.
- [ ] UDP configured bitrate is not called maximum throughput.
- [ ] WSL2 results are not described as physical or internet capacity.
- [ ] Public routes expose no private device identifiers, hashes, report paths, or raw configuration evidence.
- [ ] No client-side API token or secret is introduced.
- [ ] Loading, unavailable, empty, and success states are distinct.
- [ ] No placebo controls or unimplemented network actions are introduced.
- [ ] Tests and verification claims match actual executed evidence.
