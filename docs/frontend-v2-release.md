# Frontend V2 release and deployment checklist

## Verified release

PR #3 merged as `7eff34c2c6abb3b0c0f80bad66e10daa7bd682fa`. Tested head `6b360b09791cb02487e07e8554669c5bb8391eba` passed push run [50038990996](https://github.com/Aldy0125/netconfig-auditor/actions/runs/50038990996) and PR run [50039022822](https://github.com/Aldy0125/netconfig-auditor/actions/runs/50039022822): 38 backend tests, 375 unit tests, lint, public/private builds, Chromium checks across 10 widths, both themes, 26 contrast pairs, CSV evidence, section links and keyboard focus. Artifact 17107129526 inspected for desktop/mobile, audit, topology, experiment evidence and workspace layouts. No visual merge blocker identified in checked scope. Mobile evidence remains long; unconnected private operations are not implemented. Safari, Firefox, physical devices and production are not verified.

## Deployment preparation (not deployed)

Automatic Git deployments are paused with `git.deploymentEnabled: false` in `frontend/vercel.json` while deployment is deferred. A Vercel success status was observed on the review branch after push; the existing integration was still active. No deployment command was invoked, and that status alone does not verify the served production revision. Re-enable Git deployments only as part of a separately authorized release. See [Vercel Git configuration](https://vercel.com/docs/project-configuration/git-configuration).

The Vercel config is retained from the repository's deployment-readiness branch, not an external template. Import the repository with:
- Production branch: main
- Root directory: frontend
- Framework: Vite
- Node.js: 24.x (matches CI)
- Install: npm ci
- Build: npm run build
- Output: dist
- VITE_APP_MODE=public
- VITE_API_BASE_URL=https://api.alldyputra.my.id

No token, private URL or secret may be included in VITE_ variables; these are public build-time values. Do not expose the private workspace as a production build. The planned custom domain is dashboard.alldyputra.my.id. Existing FastAPI CORS defaults allow this exact origin; verify the actual deployed configuration. If a temporary Vercel origin is used, it may require a narrow explicit allowlist update by the administrator; do not use wildcard CORS or disable WAF/authentication.

After connecting Vercel, check deployment logs, HTTPS/domain ownership, public health and summary/baseline responses from the actual origin, browser CORS, private route rejection, API failure/retry, mobile and both themes. The static controlled experiment snapshot remains available without the local backend; API-dependent panels must indicate unavailable data when the WSL host/tunnel is offline. Do not claim live telemetry. No live deployment was performed by this documentation/configuration change.
