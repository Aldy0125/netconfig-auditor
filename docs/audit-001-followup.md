# Audit 001 follow-up

14 December 2026. Revision of frontend branch `feature/frontend-redesign-antislop`, base `303cd11`. Anti-Slop v4.1.1 During mode. Concept E, Engineering Audit Console, remains the approved direction. ENERGY 2 / RHYTHM 2 / MOTION 1. This is the implementation of the targeted audit findings, not a new redesign or a second independent audit.

## Resolution

| Finding | Resolution | Verification |
| --- | --- | --- |
| 1 | Runtime shape and consistency checks for the two public APIs, ten-second timeout, cancellation on unmount, independent error and Retry | Real API success, deliberately malformed HTTP 200 responses, incomplete nested experiment, request timeout, retry and actual empty history in Chromium |
| 2 | Audit counts explicitly refer to report files, including multiple versions of runs. Score is not topology coverage or compliant report share. | API comparison; existing 13 reports, 10 compliant, 3 drift, 0 invalid, 93.41% mean and one device with history unchanged |
| 3 | Relative scale stated above comparisons and on each metric; packet totals from API, separate from unweighted mean; no significance claim | Real eight means and packet totals tested against API; 46 / 66,147 and 25 / 66,155 |
| 4 | UDP uses the configured iPerf3 sending rate, not a maximum-capacity measurement; no hardcoded sending rate | Recorded methodology and source inspection |
| 5 | Panel-specific responsive loading reservations | Real requests held and released; measured panel heights in browser |
| 6 | Compact rail follows width until user makes a manual choice; labels on hover/focus, dismiss with Escape; touch uses labeled drawer | Resize, hover, keyboard focus, touch emulation |
| 7 | Path changes reset scroll and focus main; closing drawer without navigation restores appropriate trigger | Desktop and mobile navigation assertions across all six routes |
| 8 | Use existing Lucide Waypoints domain icon for FRR router rather than wireless access point | Visual inspection of all five nodes; no topology change |
| 9 | Segoe UI/system stack without undeployed Inter | CSS and DESIGN.md |
| 10 | Product name visible in compact and mobile header; Network mark preserved | Responsive browser checks and screenshots |
| 11 | Single compact topology statistics line, reduced spacing | Source and screenshots |
| 12 | Remove redundant context labels, consistent UTC date formatting, keep Project 4 identity in footer | Desktop/mobile screenshots and data check |
| 13 | Mobile topology uses left icons and adjacent labels with vertical connectors | Width sweep and mobile screenshot |
| 14 | Real tracked repository paths, evidence first for Automated Testing; pending integration explicitly identified | Verified each displayed path with git ls-files and exercised all six pages |
| 15 | System-color track, fill and connector, with visible focus indicator | Chromium forced-colors check and screenshot |
| 16 | **Deferred by scope decision**: dead code/assets, Recharts and lockfile retained. Documentation corrected only. | No dependency/lockfile or retained component deletion |

The private workspace paths are textual references, not browser downloads or newly integrated functionality. Counts are deliberately not deduplicated. API behavior, source evidence, backend, authentication, Ansible, topology declarations, configuration and scripts are unchanged.

## Executed regression checks

- Frontend ESLint and TypeScript compilation passed, both public and private production builds passed (public JS 285.06 kB, private JS 291.59 kB, shared CSS 23.53 kB; uncompressed local output).
- 36 backend API tests and 335 unit tests passed using Python unittest.
- Chromium browser regression against actual FastAPI responses and existing report files; simulated network failures and malformed transport responses are test-only. A separate empty reports directory exercises genuine empty history, without deleting data.
- Both theme token palettes meet 4.5:1 for 18 text pairs and 3:1 for eight non-text pairs. Forced-colors mode additionally verifies distinct track and fill backgrounds.
- All ten public widths (320, 390, 580, 767, 768, 900, 1024, 1100, 1280, 1440 px), six private routes and 200% root text enlargement. Visible controls are at least 44 × 44 px; no horizontal page overflow in the checked widths.
- Runtime assertions: public mode redirects private routes, no /api/v1 requests from the browser, normal interaction produces no console or page errors.
- Final browser smoke suite exited 0. Loading reservations (height in CSS px, loading → resolved): 1440 px audit 381 → 384, experiment 909 → 915.625; 390 px audit 676.5 → 684.109375, experiment 1577 → 1595.375. These are panel measurements, not a CLS or performance score.

### Interaction record

| Control | Observed result |
| --- | --- |
| Theme toggle | Both directions, persisted setting on reload |
| Sidebar toggle | Collapse/expand and accessible expanded state; automatic compact layout before manual preference |
| Compact link | Hover/focus reveals label; Escape dismisses; active link remains identified |
| Overview, each of six private destinations, and Return to Overview | Real route change; correct heading; new route focuses main and scrolls to top |
| Menu | Touch, pointer and keyboard open labeled modal; focus moves to Close |
| Drawer Close, Escape, backdrop | Close; return focus to trigger |
| Drawer navigation | Close; new route focuses main rather than hidden drawer or old trigger |
| Skip to content | Visible focus; Enter focuses main |
| Retry | Independent API error or empty state recovers from actual endpoint; focus remains in panel |

## Delivery Gate

The original design direction and full baseline gate are in `DESIGN.md` and `docs/frontend-redesign-verification.md`. All applicable rules rechecked for the targeted changes; PASS means supported by source inspection and the regression evidence above, not universal device/browser coverage.

### Hard Gate

| Rule | Result | Evidence |
| --- | --- | --- |
| R-02 | PASS | New UI copy uses no em dash. |
| R-03 | PASS | Responsive width sweep and topology reflow, no horizontal overflow. |
| R-17 | PASS | Real API counts, means, packet totals, and actual declared topology. |
| R-18 | PASS | No fictional testimonials or profiles added. |
| R-23 | PASS | Approved revision uses the existing Network mark/navigation and installed Waypoints icon. No new external asset. |
| R-24 | PASS | All visible private destinations and return links exercised; public gating retained. |
| R-25 | PASS | Both token contrast tests and forced-colors bar check. |
| R-26 | PASS | Actual control behavior in interaction record; no added placebo controls. |
| R-27 | PASS | Invalid, delayed, failed, empty, loading, retry and success responses checked independently. |
| R-28 | PASS | No FAQ. |
| R-32 | PASS | Skip link, modal focus trap, compact link focus, route focus, Escape and Retry tested. |
| R-33 | PASS | Final implementation directly in TypeScript/TSX/CSS; no source-rewrite script is part of the application. |
| R-34 | PASS | Both themes built and checked at responsive widths. |
| R-35 | PASS | Real backend, lint, production builds and browser interaction record above. |
| R-36 | PASS | Report-file counts and mean clarified; UDP rate, relative bar scale and lab limitations stated. |
| R-37 | PASS | Existing approved Concept E and Design Read retained in DESIGN.md. |
| R-38 | PASS | Real data and repository paths only; unconnected capabilities remain explicitly pending. |
| R-39 | PASS | Native controls/dialog, active and accessible names, keyboard and touch checks, reduced-motion CSS retained. |
| R-40 | PASS | Reserved responsive loading height, no external font/script or fabricated performance score. |

### Purpose-Gate

| Rule | Result | Evidence |
| --- | --- | --- |
| R-01 | PASS | No decorative gradient or glow. |
| R-04 | PASS | Domain-specific Waypoints router and Monitor host icons. |
| R-06 | PASS | System fonts for legibility without network dependency; monospace technical identifiers. |
| R-07 | PASS | No decorative texture or background grid. |
| R-08 | PASS | No decorative action arrows. |
| R-09 | PASS | Dates and design context convey evidence, not promotion. |
| R-10 | PASS | No glassmorphism. |
| R-12 | PASS | Overlay-only shadows for drawer and tooltip. |
| R-13 | PASS | No glow. |
| R-14 | PASS | Audit, topology and measurement layouts remain distinct. |
| R-19 | PASS | No decorative animation; motion dial 1. |
| R-22 | PASS | Only declared topology diagram, no generic illustration. |

### Liveliness

| Item | Result | Evidence |
| --- | --- | --- |
| Design Read and dials | PASS | ENGINEERING Audit Console, ENERGY 2 / RHYTHM 2 / MOTION 1 retained. |
| Dial consistency | PASS | Technical density, clear hierarchy and no display animation. |
| Focal point | PASS | Drift count remains dominant; testing leads with recorded experiment rather than status. |
| Whitespace | PASS | Compact topology metrics, dividers and grouped evidence. |
| Deliberate accent | PASS | Existing blue for navigation/diagram, distinct semantic audit colors. |
| Identity motif | PASS | Node-and-link diagram, technical numeric alignment and persistent product name. |

### Craftsmanship and quality locks

| Rule | Result | Evidence |
| --- | --- | --- |
| C-1 | PASS | Changes tied to numbered audit findings and documented direction. |
| C-2 | PASS | Interaction record, no new fake controls. |
| C-3 | PASS | Workspace artifacts verified in git; test evidence first. |
| C-4 | PASS | Invalid API, timeout, retry, empty history, forced colors, touch, keyboard, two themes. |
| C-5 | PASS | Real report data and artifact paths; no fabricated claim. |
| R-05 | PASS | Same non-template Overview hierarchy, differentiated private content. |
| R-11 | PASS | Existing control/panel/dialog radius distinction. |
| R-15 | PASS | Retry, Return to Overview and named destinations. |
| R-16 | PASS | Factual audit and measurement labels only. |
| R-20 | PASS | Name visible in compact/mobile and domain diagram preserved. |
| R-21 | PASS | Light and dark tested and preference retained. |
| R-29 | PASS | Existing semantic palette and blue accent retained. |
| R-30 | PASS | Original project-specific console, no copied product interface. |
| R-31 | PASS | DESIGN.md records why fonts, topology, chart semantics and space reservations changed. |

Skill coverage: core, UI, copywriting, human/accessibility, layoutmobile and code/comment guidance. Pixel extraction N/A: no approved reference for pixel matching.

## Scope limits

No backend deduplication, dead-code or dependency removal, private API integration, live network measurement, or production deployment. Chromium headless only: Safari, Firefox, physical devices, actual browser zoom and screen-reader experience are not independently verified. Root text enlargement is not a substitute for all zoom/accessibility tests. Loading height is an estimate for recorded content, not a measured Core Web Vitals score. See the baseline verification for reproducible server startup and smoke test commands.
