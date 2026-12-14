# NetConfig Auditor | Design direction

Approved direction: Concept E, scope 4, both light and dark, interpreted as an Engineering Audit Console with a frontend-wide redesign. Anti-Slop v4.1.1 mode During. Existing backend and security boundaries remain unchanged.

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

Neutral borders separate sections. Interactive boundaries use a higher contrast border. Status colors always accompany text. Inter with system fallback preserves project typography, monospace is reserved for identifiers and tabular digits for audit and measurement values. Body 14-16px, headings 28-32px and section headings 18-22px. Spacing scale 4/8/12/16/24/32/48px. Controls 6px radius, panels 8px, dialogs 12px; shadows only on overlay surfaces. No background grids, gradients, decorative glow, glass, or animation loops. Existing Network mark and domain-specific Lucide icons are retained for recognition.

Light and dark share markup and semantic CSS variables; initial setting follows the system, manual preference persists where storage is available. Both themes receive the same checks. Controls use native interaction semantics, focus rings, and 44px touch targets. Mobile uses a keyboard-accessible modal navigation drawer; tablet can collapse the rail; desktop uses a grouped sidebar. Reflow follows content fit, with no page overflow and no loss of evidence.

## Evidence and scope

- Overview exclusively uses /api/public/summary and /api/public/experiments/normal-operation, with independent loading, empty, error and success states. API values are not replaced with samples.
- Historical audit counts and average compliance score are separate quantities, not live status or a live health score.
- The H1-R1-R2-R3-H2 diagram represents declared topology, not verified connectivity. Links are undirected. Node counts describe the declaration, not online devices.
- Experiment comparisons show direction, means, spread, units and recorded methodology. The WSL2 lab is not physical network or internet capacity. No fabricated delta or test result.
- Six private workspace routes and public gating remain. Unintegrated workflows state what exists and what is not connected; no placebo run/restore/export controls. Automated Testing may reuse the same public recorded experiment, not execute tests.
- Backend, auth, WAF, raw evidence, backups, configs and automation remain untouched. Private API integration requiring authentication is a separate concern.

## Delivery gates

Apply the complete core R-01 through R-40, craftsmanship C-1 through C-5 and relevant UI, copywriting, human, mobile and code-comment checklists from docs/anti-slop. Pixel measurement is not applicable because no reference for extraction was approved. Verify build/lint, all accessible controls, both themes, breakpoints, API failure/empty conditions and regression tests. Record actual results in docs/frontend-redesign-verification.md; do not ship a claimed PASS without evidence.
