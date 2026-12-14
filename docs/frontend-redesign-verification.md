# Frontend redesign verification

Date: 14 December 2026. Scope: Engineering Audit Console, Concept E / scope 4 / light and dark. Anti-Slop v4.1.1, During mode. Local checkout based on main at `1b487b7`.

This is a frontend verification report, not a claim about deployed production availability or complete private workflow integration. The redesign preserves backend sources, API routes, authentication, WAF configuration, evidence files, automation and dependency lockfiles. The browser exercised the actual local FastAPI service reading the existing reports, not fabricated sample records.

## Executed checks

| Check | Result |
| --- | --- |
| Frontend baseline npm ci, lint and production build | PASS |
| Final npm run lint and npx tsc -b | PASS |
| Final public Vite production build | PASS; 281.04 kB JS (89.18 kB gzip), 22.08 kB CSS |
| Final private Vite production build | PASS; 286.87 kB JS (90.75 kB gzip), 22.08 kB CSS |
| Baseline public Vite build | 722.81 kB JS (213.72 kB gzip); chunk over 500 kB warning |
| Final public and private bundle warning | No chunk over 500 kB warning |
| Backend API regression (36 tests) | PASS both before and after |
| Audit history regression (9 tests) | PASS both before and after |
| Chromium UI regression (frontend/tests/ui_smoke.py) | PASS |
| Contrast, computed from semantic tokens | PASS for 18 text pairs ≥ 4.5:1 and 8 non-text pairs ≥ 3:1 per theme |
| Browser console and runtime | No console errors or uncaught page errors in normal public and private navigation; expected network failures only during explicitly aborted requests |
| Layout | No document horizontal overflow at 320, 390, 580, 767, 768, 900, 1024, 1100, 1280, 1440 px in both public themes; measured visible controls ≥ 44 × 44 px |
| Private routes | All six routes in both themes, at 320, 390, 768, 1024 and 1440 px |
| 200% text | Root text size increased to 32 px on mobile; no document overflow in either theme |
| Evidence | Displayed status counts, audit total, average score and eight experiment means match real API responses; five declared nodes and explicit non-live note |
| Public / private separation | Public /audit navigates back to Overview; normal browser sessions make no /api/v1/ requests; authenticated backend regression suite still passes |

The reduction in emitted JS size is a local build measurement, not a measured page-load improvement. No Lighthouse score, Core Web Vitals, deployment or live network measurements were made. Browser testing used Chromium headless, not Safari or Firefox. Appearance was also inspected in screenshots of desktop and mobile Overview, workspace status, testing, drawer and empty history. The standard Playwright browser download was blocked in this environment, so the tests used a locally obtainable Chromium executable.

## Interaction record (R-26, R-32, R-35)

| Control | Observed behavior |
| --- | --- |
| Theme button | Light → dark and dark → light work; system color preference used initially, theme persists when the public page reloads |
| Desktop sidebar collapse / expand | Width changes, accessible expanded state updates, compact active route stays marked |
| Public Overview link | Opens Overview; only public destination is visible |
| Infrastructure as Code link | Opens route and displays available capabilities and unconnected integration |
| Configuration Automation link | Opens route and displays actual project status |
| Validation & Audit link | Opens route and displays public summary/private integration boundary |
| Backup & Restoration link | Opens route with sandbox vs live restore distinction |
| Automated Testing link | Opens route and renders real public experiment evidence; no execution control |
| Version Control link | Opens route without fabricated commits or branch status |
| Return to Overview | Returns from each private workspace to Overview and retrieves evidence |
| Mobile menu trigger | Opens native modal, sets expanded state, moves focus to Close navigation menu |
| Mobile drawer links | All workspace destinations work and close the drawer; public Overview also closes the drawer |
| Mobile Close, Escape and backdrop | Close drawer; Escape restores focus to trigger; keyboard Tab and Shift+Tab work |
| Skip to content | Keyboard focus ring visible; Enter focuses main content |
| Audit Retry | Aborted real request displays localized error; retry performs request, restores data and retains focus in section |
| Experiment Retry | Aborted real request displays localized error; audit remains usable; retry retrieves recorded experiment and retains focus |
| Empty history Retry | A backend pointed to a genuinely empty temporary reports directory returns no audit reports; real request restores repository evidence on retry |

Both real requests were held to inspect loading states, then released. Each endpoint was aborted independently in both themes, without changing or synthesizing data. The no-experiment fallback for a null payload was inspected in source; the real API normally returns populated results or a non-2xx unavailable response. No null payload was fabricated to force the branch.

## Full Delivery Gate

PASS below means the applicable rule is met in the redesign within the scope of the checks described above. N/A conditions are explicit. Future private workflow integration, production deployment and cross-browser verification are outside this frontend redesign.

### Hard Gate

| Rule | Status | Evidence |
| --- | --- | --- |
| R-02 | PASS | New UI copy uses sentence case, no em dashes. |
| R-03 | PASS | Width sweep and mobile targets verified; topology reflows vertically. |
| R-17 | PASS | API comparison checks against existing audit and experiment evidence; topology from declared lab. |
| R-18 | PASS | No testimonials, avatar or fictional people added; old generic profile removed. |
| R-23 | PASS | Approved direction; preserves existing Network glyph and route identities, no invented assets or statistics. |
| R-24 | PASS | All visible destinations tested; pending workspaces explicitly labeled, public routes remain gated. |
| R-25 | PASS | 18 text and 8 non-text token contrast pairs verified per theme. |
| R-26 | PASS | Interaction record above; Help and Notifications placeholders removed; no execution, export or search placebo controls. |
| R-27 | PASS | Independent loading, failure, retry and empty history verified; experiment empty fallback inspected; API failure does not hide other data. |
| R-28 | PASS | No generic FAQ. |
| R-32 | PASS | Keyboard Tab/Shift+Tab/Enter/Escape, focus ring, skip link, drawer and retry focus tested. |
| R-33 | PASS | Components and CSS implemented directly in source; no source-rewrite script shipped. |
| R-34 | PASS | Both themes verified across breakpoints, routes, states and persistent preference. |
| R-35 | PASS | Both production builds, real browser interaction record and backend regressions above. |
| R-36 | PASS | Historical counts, experiment units, declared topology and WSL2 limitations stated; no extrapolated compliance/security/performance claim. |
| R-37 | PASS | DESIGN.md records approved direction before frontend changes; pixel extraction not invoked without an agreed reference. |
| R-38 | PASS | Real evidence only; pending workflows explicitly identified, no dummy data or ghost links. |
| R-39 | PASS | Native buttons, links and dialog; accessible names, decorative icons hidden from AT, visible hover/active/focus, lang, titles, landmarks, reduced-motion support and no blocked zoom. |
| R-40 | PASS | No external render-blocking scripts or unsized media; loading space reserved; no unmeasured performance score. |

### Purpose-Gate

| Rule | Status | Evidence |
| --- | --- | --- |
| R-01 | PASS | Neutral surfaces plus blue interaction accent, no decorative gradients. |
| R-04 | PASS | Existing Network glyph and relevant host/router/workspace icons; no decorative icon wrappers. |
| R-06 | PASS | Existing sans typography with system fallback; mono for node identifiers, tabular digits for evidence. |
| R-07 | PASS | No decorative texture or background grid. |
| R-08 | PASS | No gratuitous arrow on CTAs; rail icons express an actual action. |
| R-09 | PASS | Date and Design view labels carry source context, not promotional badges. |
| R-10 | PASS | No glassmorphism or backdrop-filter. |
| R-12 | PASS | Shadow reserved for drawer elevation. |
| R-13 | PASS | No glow. |
| R-14 | PASS | One main audit section; unboxed distribution, topology and metric comparisons, no nested card grid. |
| R-19 | PASS | Motion dial 1; no animation loops or decorative entrance transitions. |
| R-22 | PASS | Only relevant declared topology diagram, no unrelated illustration. |

### Liveliness

| Item | Status | Evidence |
| --- | --- | --- |
| Design Read | PASS | DESIGN.md sets ENERGY 2 / RHYTHM 2 / MOTION 1 before code changes. |
| Dial consistency | PASS | Restrained shell, differentiated evidence layout, no decorative motion. |
| Focal point | PASS | Overview emphasizes drift count; workspace emphasizes actual integration status. |
| Whitespace | PASS | Separates audit metrics, topology, measurement methodology and status. |
| Deliberate accent | PASS | Blue marks active route and technical focus; semantic statuses remain distinct. |
| Identity motif | PASS | Five-node topology, direct links, aligned technical labels and numeric comparison. |

### Craftsmanship and Quality Locks

| Rule | Status | Evidence |
| --- | --- | --- |
| C-1 | PASS | Major visual decisions have written reasons in DESIGN.md. |
| C-2 | PASS | Every shipped control performs the behavior recorded above. |
| C-3 | PASS | Layout follows audit, topology and experiment evidence rather than filler sections. |
| C-4 | PASS | Tested themes, responsive layouts, keyboard and independent API states. |
| C-5 | PASS | Evidence from existing endpoints and repository; no speculative claims. |
| R-05 | PASS | Audit focus, topology and two-direction comparisons use different layouts; no generic bento layout. |
| R-11 | PASS | Defined control/panel/dialog radii of 6/8/12px, no global pill styling. |
| R-15 | PASS | Explicit Retry, Return to Overview, and action-specific navigation. |
| R-16 | PASS | Technical factual copy with no marketing buzzwords. |
| R-20 | PASS | Identity tied to configuration drift, declared topology and FRRouting/Containerlab evidence. |
| R-21 | PASS | Both themes requested and implemented; follows system preference initially. |
| R-29 | PASS | Neutral palette, a single blue interaction accent, semantic colors reserved for audit results. |
| R-30 | PASS | Original project-specific engineering composition; no clone. |
| R-31 | PASS | Token and composition reasons recorded in DESIGN.md. |

## Skill supplements

- Core: all 40 rules and craftsmanship checks above.
- UI: intent-driven composition, theme consistency, nested-box avoidance, real controls, meaningful charts and explicit states.
- Copywriting: concrete engineering terms, true claims, short labels and action-specific wording. No generic marketing claims or inflated prose.
- Human: contrast pairs, native semantics, keyboard use, focus ring, touch targets, zoom and no color-only status.
- Layoutmobile: content-based reflow, mobile drawer and compact rail; viewport checks with no document overflow.
- Code: new comments explain browser storage fallback and verification scope; no decorative banners or narrated statements. Backend logic and its comments were not edited.
- Pixel: N/A; no owner-approved reference was supplied for pixel extraction or cloning.

## Reproduce locally

Install frontend dependencies with `npm ci`. Use the existing backend environment and optional Python Playwright browser testing dependency (`python -m pip install playwright`, then `python -m playwright install chromium`). No browser dependency was added to the project lockfile.

Start the real backend from the root:

```bash
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In separate terminals in frontend, start both frontend modes:

```bash
VITE_APP_MODE=public npm run dev -- --port 5173 --bypass-lock
VITE_APP_MODE=private npm run dev -- --port 5174 --bypass-lock
```

To include empty history testing, start a second backend with a new temporary, genuinely empty reports directory (no existing reports are deleted or altered):

```bash
NCA_EMPTY_DIR="$(mktemp -d)" python -c 'import os, uvicorn; from pathlib import Path; from backend.app.main import app; app.state.reports_root=Path(os.environ["NCA_EMPTY_DIR"]); uvicorn.run(app, host="127.0.0.1", port=8001)'
```

Run from the repository root:

```bash
NCA_EMPTY_API_URL=http://127.0.0.1:8001 python frontend/tests/ui_smoke.py
```

Optional: set NCA_CHROMIUM to an existing Chromium executable, NCA_SCREENSHOTS to a screenshot output directory, or NCA_PUBLIC_URL and NCA_PRIVATE_URL for different local origins. The script reads actual existing evidence and assumes the repository contains the recorded non-empty audit and experiment reports.
