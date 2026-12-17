# Infrastructure workspace integration candidate

Read-only declared inventory through `/api/v1/devices`. Source is `backend/config/devices.json` via the existing authenticated FastAPI route. The local private Vite proxy uses the same origin; no external API base is used for the credential. A token is entered for one request and not retained in React state, localStorage, sessionStorage or build variables. Clear/exit discards the loaded view; refresh requires a new token. Never treat manifest interfaces or OSPF configuration as live state.

No router writes, new endpoints, authentication changes or deployment. CI uses an ephemeral token generated on the runner and the real local backend; checks unauthorized access, exact manifest values, invalid response, clearing and leaving the view, responsive themes and GET-only behavior. Candidate verification pending.

## Configuration Automation preparation

The companion automation panel uses the existing `ansible/inventory/three-node.yml` and `ansible/playbooks/configure_three_node.yml`. The allowlist is list-hosts, audit check mode and apply preview check mode, as documented in `ansible/README.md`. It generates downloadable plain-text plans; no dynamic shell arguments, API calls, execution controls or claim of job completion. Actual execution and evidence ingestion require separate authenticated, scoped integration. Tests exercise actual downloads and no API calls. The first inventory build failed TS1294 (parameter property with erasableSyntaxOnly); corrected in be676bb. New combined candidate verification is pending.
