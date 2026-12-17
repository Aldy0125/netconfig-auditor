# NetConfig Auditor | Design direction

Approved design direction implemented on main through PR #2 on 17 December 2026; further frontend work follows the same design tokens and evidence boundaries. Approved direction: Concept E, scope 4, both light and dark, interpreted as an Engineering Audit Console with a frontend-wide redesign. During was used for the historical redesign. Resolve the current session mode using AGENTS.md and the Anti-Slop core. Existing backend and security boundaries remain unchanged.

## Design Read

An engineering audit dashboard for network engineers, administrators and academic reviewers, with a restrained technical-industrial visual language. ENERGY 2 / RHYTHM 2 / MOTION 1.

The Overview helps readers assess historical configuration findings first, then understand the declared lab and examine recorded network experiments. The repeated identity motif is the node-and-link diagram and aligned, tabular technical values. Each screen has a focal point; spacing and dividers group content instead of nested cards.

## Tokens

| Role | Light | Dark | Reason |
| --- | --- | --- | --- |
| Canvas | #F4F6F8 | #0F1720 | Neutral background keeps attention on evidence. |
| Surface | #FFFFFF | #17232F | Distinguishes reading areas with minimal elevation. |
| Text | #162838 | #E9F0F6 | Strong contrast for technical reading. |
| Muted text | #536477 | #B4C1D0 | Secondary information remains legible. |
| Accent | #175C9E | #78B9F1 | Single interaction accent for active navigation and links. |
| Compliant | #197044 | #75D5A2 | Audit result only. |
| Drift | #875600 | #F1C66D | Audit result only. |
| Invalid | #AD333D | #FFA9AD | Audit result only. |

Neutral borders separate sections. Interactive boundaries use a higher contrast border. Status colors always accompany text. Segoe UI and system fonts require no font download; monospace is reserved for identifiers and tabular digits for audit and measurement values. Body 14-16px, headings 28-32px and section headings 18-22px. Spacing scale 4/8/12/16/24/32/48px. Controls 6px radius, panels 8px, dialogs 12px; shadows only on overlay surfaces. No background grids, gradients, decorative glow, glass, or animation loops. Existing Network mark and domain-specific Lucide icons are retained for recognition.

Light and dark share markup and semantic CSS variables; initial setting follows the system, manual preference persists where storage is available. Both themes receive the same checks. Controls use native interaction semantics, focus rings, and 44px touch targets. Mobile and touch-only layouts use a keyboard-accessible modal navigation drawer; the desktop rail adapts to width until manually toggled and labels compact links on hover and keyboard focus. Reflow follows content fit, with no page overflow and no loss of evidence. Panel-specific loading height estimates reserve reading space while the independent requests resolve.

## Evidence and scope

- Overview fetches only /api/public/summary and /api/public/experiments/normal-operation, with independent loading, empty, error and success states. Public response validation and a ten-second timeout expose failures without presenting them as empty history. API values are not replaced with samples. A separately labeled, bundled public aggregate snapshot from the published 15 December CSV presents controlled scenario comparisons; it is not live data and is not used as an API fallback.
- Historical total_audits counts unique (device, run_id) pairs. With include_counts=true, report_files counts exports and evidence_sources counts distinct evidence paths. These counts do not establish topology coverage. Average compliance score is a separate quantity, not live device status or a live health score.
- The H1-R1-R2-R3-H2 diagram represents declared topology, not verified connectivity. Links are undirected. Node counts describe the declaration, not online devices.
- Experiment comparisons show direction, means, spread, units and recorded methodology. Each relative scale is visible before the bars; UDP throughput uses the configured sending rate, and packet totals are separate from mean loss. The WSL2 lab is not physical network or internet capacity. No fabricated delta or test result.
- Six private workspace routes and public gating remain. Unintegrated workflows state what exists and what is not connected; no placebo run/restore/export controls. Automated Testing may reuse the same public recorded experiments, not execute tests.
- Backend, auth, WAF, raw evidence, backups, configs and automation remain untouched. Private API integration requiring authentication is a separate concern.

## Delivery gates

Apply the complete core R-01 through R-40, craftsmanship C-1 through C-5 and relevant UI, copywriting, human, mobile and code-comment checklists from docs/anti-slop. Pixel measurement is not applicable because no reference for extraction was approved. Verify build/lint, all accessible controls, both themes, breakpoints, API failure/empty conditions and regression tests. The initial verification is recorded in docs/frontend-redesign-verification.md; follow-up results are recorded in docs/audit-001-followup.md. Do not ship a claimed PASS without evidence.
