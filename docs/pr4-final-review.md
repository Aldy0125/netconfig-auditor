# PR 4 final review

Review date: 17 December 2026. Base `70962ffa1dc33614d2f2587da5a13eae08d8b31d`, original candidate `8093c39a81c9b23728ab9607b827726df25c1c8e`. Review includes the security corrections committed with this document. See [handover](PROJECT_HANDOVER.md) for final GitHub checkpoint and CI status.

## Scope and implementation

Reviewed all 18 original PR files, FastAPI authentication and endpoint boundaries, response models, backup metadata handling, existing tests, the seven required project documents and all 20 skill identities. Applied GitHub Manager, Security Auditor, Backend Engineer, Network Dashboard, React browser guidance, Playwright and relevant Anti-Slop UI/copy/accessibility/mobile checks. Academic, network and IaC skills informed the readiness and runtime limits. No redesign, new dependency in the application, deployment command, DNS change, router apply or restore. The existing external deployment automation incident is recorded below.

Anti-Slop During (explicit session instruction). Design Read: engineering audit console for network engineers and academic reviewers, using the existing six-reference V2 system, ENERGY 2 / RHYTHM 2 / MOTION 1. IBM light surfaces, Linear dark surfaces, GitHub evidence rows, HashiCorp capability grouping, SAP chrome and Vercel gutters remain unchanged.

## Security findings and corrections

| Finding | Evidence and disposition |
|---|---|
| Malformed non-ASCII bearer input produced HTTP 500 | Reproduced through TestClient using a non-ASCII header byte. `compare_digest` on text rejects non-ASCII. Compare encoded bytes instead; invalid credentials now return 401. Valid credentials and missing-configuration 503 behavior remain tested. Low severity robustness issue; no authentication bypass observed. |
| Private responses lacked an explicit no-store policy | Reproduced on successful metadata and 401/404/422/503 responses. Added private-route `Cache-Control: no-store`; public health behavior remains unchanged. Defense in depth for direct private API consumers; existing frontend already requests no-store. No cache disclosure was demonstrated. |
| Ansible plan text contained an em dash | Replaced with a colon to satisfy the active copy rule. Commands and behavior unchanged. |

Four regression tests first failed for the two backend findings, then passed after correction; all six existing authentication tests also passed. No weakening of authentication, CORS, path validation or backup integrity checks.

Private browser requests use fixed same-origin GET paths, omit cookies, reject redirects and apply a ten-second timeout. Tokens are entered in password fields and not persisted; audit and backup tokens remain in component memory only until lock/exit or a list-request failure. React renders report differences as text. Public routes do not fetch authenticated records. Configuration plans contain fixed allowlisted commands and make no API requests. There is no execution API or working restore button.

`npm audit --json` reported zero known vulnerabilities for the installed lockfile on the review date. This is not a general security certification or a Python advisory scan. Installed tools and raw screenshots/logs remain local; authenticated audit screenshots were not captured or published.

After the review commit was pushed, the existing Git integration returned a Vercel success status. No deployment command was invoked, but this external automation means deployment deferral was not enforced by the previous config. Added `git.deploymentEnabled: false` to `frontend/vercel.json` before merge, following the [official configuration](https://vercel.com/docs/project-configuration/git-configuration). No DNS or service was changed. The previous status does not establish the production serving revision.

## Executed checks

- `npm run lint`: passed.
- Public and private `npm run build`: passed, Vite 8.4.1 from lockfile.
- Existing Chromium suite against real FastAPI: passed before and after the corrections. Final run used Python 3.13 and pinned FastAPI 0.165.0, Uvicorn 0.55.0, Pydantic 2.14.4 and HTTPX2 2.17.0. Reused installed Playwright 1.66.0 and Chromium binaries; no browser reinstall.
- Six workspace routes, public private-route rejection, both themes, ten general viewport widths, four authenticated-layout widths, keyboard navigation, 200% text, forced colors, loading/error/empty/retry, malformed responses and timeout checks passed.
- Actual declared inventory and audit/diff responses matched the UI. Backup tests used the existing explicitly labeled isolated CI fixtures with real hash verification; they are not operational backup evidence. Actual text downloads and checkout SHA checks passed.
- Original Linux CI runs [50055895520](https://github.com/Aldy0125/netconfig-auditor/actions/runs/50055895520) and [50055885045](https://github.com/Aldy0125/netconfig-auditor/actions/runs/50055885045) passed 38 backend and 375 unit tests. Final head `6569109` passed [50074547594](https://github.com/Aldy0125/netconfig-auditor/actions/runs/50074547594) and [50074534031](https://github.com/Aldy0125/netconfig-auditor/actions/runs/50074534031), including all 42 backend and 375 unit tests, builds/lint and Chromium checks. Merge `a17e1bb` followed those gates.
- Windows baseline: 37/38 backend and 366/375 unit tests passed; the remaining tests encountered unavailable symlink privileges or POSIX mode differences, including an existing restore-CLI expectation affected by the private-directory check. The pinned backend run reproduced the same symlink limitation. Tests were not skipped or relaxed. Windows is not a substitute for the Linux automation test gate.

Observed local API timings after correction: 20 sequential HTTP requests per endpoint after one warm-up, real repository data, browser checks running concurrently. Health median 2.613 ms/max 3.189 ms; public summary median 29.960 ms/max 35.798 ms; normal-operation experiment median 21.528 ms/max 30.403 ms. These are local Windows observations, not an isolated load benchmark, an SLA or evidence of speedup. No cache optimization was introduced: current evidence does not justify the invalidation risk for file-backed audit and integrity data.

## Visual gate

Reviewed actual local screenshots for public desktop/light and mobile/dark, private automation/dark and backup/light. Existing browser assertions cover the other routes and loaded authenticated layouts. The mobile page is long but readable; command text wraps within its field. No visual merge blocker was found in this checked Chromium scope.

Scoped Anti-Slop gate for the existing V2 PR integration and the one-line text correction:

- R-02/R-15/R-16/R-36/R-38 PASS: corrected plan punctuation; action-specific labels and recorded data; no added outcome claims.
- R-03/R-25/R-32/R-34/R-39 PASS: browser viewport, keyboard, theme and resize checks; 18 text contrast pairs at least 4.5:1 and eight non-text pairs at least 3:1 in both themes. Physical mobile keyboard behavior and full assistive-technology conformance are not claimed.
- R-17/R-18/R-23 PASS: no new assets or fictional metrics; CI backup fixtures remain test-only.
- R-24/R-26/R-27/R-35 PASS: actual routes, controls, downloads, API responses and failure states tested; private execution remains explicitly unconnected.
- R-37/R-40 and C-1 through C-5 PASS in checked scope: existing approved direction, documented data sources, measured loading reservation, actual execution of builds/browser suite, content-specific views and no invented results.
- Purpose and quality locks PASS in checked scope: unchanged V2 palettes, system typography, flat panels, bounded radii, status labels and technical identifiers serve the documented engineering hierarchy. No new glow, illustrations, decorative animation or branding.
- Liveliness PASS in checked scope: established 2/2/1 dials, workspace title/action hierarchy, evidence rows and blue interactive accent retained.
- Unchanged designs outside the PR: no redesign performed. Firefox, WebKit, physical devices, production, live router operations and exhaustive accessibility certification remain unverified.
