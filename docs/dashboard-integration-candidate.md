# Dashboard integration candidate

17 December 2026. Anti-Slop During; approved Concept E, Engineering Audit Console. ENERGY 2 / RHYTHM 2 / MOTION 1. Preserve the existing project mark, neutral light/dark surfaces, blue interaction accent and node/link identity. This candidate ports the previously reviewed redesign onto current main without merging unrelated history. Audit labels now describe unique device/run identities; report-file count is separate. The existing public baseline remains separate from the newer controlled experiment. No new assets, backend changes, network changes or dependencies.

## Gate status

Static inspection: source changes scoped to frontend, existing routes and public-only requests retained; no newly invented data or execution controls. Historical verification reports apply only to the old branch, not this candidate. Runtime gate pending: npm ci, lint, public/private builds, API contract and browser smoke tests, both themes, keyboard, contrast and responsive widths. Do not merge or deploy until verified. This branch is a candidate, not a released dashboard.

## Follow-up: controlled evidence view

The previous integration commit's workflow 50030063162 completed successfully, including both builds, lint, backend and unit regression and browser regression; the artifact exists. This follow-up adds a metric selector, directional comparisons on a shared scale, recovery timing and a pinned source link. The 39 allowlisted aggregate rows are transcribed from the public summary CSV; no raw records, private data, or new backend requests. Native select and source link have visible names and existing theme/focus tokens. New browser assertions cover metric changes and mobile sizing. Fresh verification is pending for this revision; earlier workflow success does not cover it.

## Multi-skill review and regression correction

The twenty installed skill files were inventoried. The UI, human, mobile, copy, code-comment, React, frontend builder, Playwright, network dashboard and engineering, IaC, backend, security, GitHub, academic, README and skill-audit guidance informed this revision. Pixel cloning is out of scope (no approved external reference); bitmap generation is unnecessary (existing native charts and icons). No new assets or lab changes.

The b71e183 push and PR jobs both reached the browser stage with builds, lint, unit and backend regression successful. Their browser assertions failed because a global selector counted the new scenario scale as a fifth baseline chart scale; the earlier startup failure did not recur. Scope baseline checks to the baseline panel and verify the separate scenario panel, all six metrics and source CSV statistics, keyboard selection, themes, and narrow layouts. Correct frontend documentation to match actual active components. New verification remains pending; do not merge on historical success alone.
