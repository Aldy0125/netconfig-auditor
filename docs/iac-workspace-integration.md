# Infrastructure workspace integration candidate

## Final status, 17 December 2026

PR #4 merged as `a17e1bb6ac2967fb8e3917959fb1e4751076f478`. Final head `6569109` passed push run `50074534031` and PR run `50074547594` with 42 backend tests, 375 unit tests, lint, both builds and real-backend Chromium checks. Local visual and security review is recorded in [pr4-final-review.md](pr4-final-review.md). All six integrations remain read-only or command preparation. WSL runtime verification and human manual timing are outstanding. Auto-deployment is paused in `frontend/vercel.json`; see [PROJECT_HANDOVER.md](PROJECT_HANDOVER.md). The candidate notes below preserve the earlier sequence and are superseded by this final status.

Read-only declared inventory through `/api/v1/devices`. Source is `backend/config/devices.json` via the existing authenticated FastAPI route. The local private Vite proxy uses the same origin; no external API base is used for the credential. A token is entered for one request and not retained in React state, localStorage, sessionStorage or build variables. Clear/exit discards the loaded view; refresh requires a new token. Never treat manifest interfaces or OSPF configuration as live state.

No router writes, new endpoints, authentication changes or deployment. CI uses an ephemeral token generated on the runner and the real local backend; checks unauthorized access, exact manifest values, invalid response, clearing and leaving the view, responsive themes and GET-only behavior. Candidate verification pending.

## Configuration Automation preparation

The companion automation panel uses the existing `ansible/inventory/three-node.yml` and `ansible/playbooks/configure_three_node.yml`. The allowlist is list-hosts, audit check mode and apply preview check mode, as documented in `ansible/README.md`. It generates downloadable plain-text plans; no dynamic shell arguments, API calls, execution controls or claim of job completion. Actual execution and evidence ingestion require separate authenticated, scoped integration. Tests exercise actual downloads and no API calls. The first inventory build failed TS1294 (parameter property with erasableSyntaxOnly); corrected in be676bb. New combined candidate verification is pending.

## Validation & Audit candidate

Earlier combined head ba639aa passed both workflows (50052399897, 50052388849), including 413 Python tests, authenticated inventory and real Ansible plan downloads. Mobile screenshots reviewed; improve command readability at narrow widths. Audit history and detail use existing authenticated same-origin GET endpoints, server filters and pagination. Token held in page memory only for repeated queries, never in storage; lock or exit discards evidence and token. No execution or raw evidence file retrieval. Tests must not upload authenticated audit screenshots. New candidate CI pending.

## Remaining workspace candidate

Backup metadata uses existing authenticated GET with device filter, pagination, lock/clear, failed integrity and empty states. CI-only temporary backup fixtures are produced using the real backup repository; no user backups are imported. Testing links four pinned public reports and identifies missing manual-versus-automated timing. Version Control records the actual private checkout SHA at build/dev-server start and links to GitHub; no remote write or live status claim. All features are read-only or command preparation. Fix audit test's ambiguous status selector. Fresh CI required; deployment explicitly deferred.
