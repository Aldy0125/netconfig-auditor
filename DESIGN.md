# NetConfig Auditor | Design system V2

V2 integrated on main through PR #3 on 17 December 2026 after successful CI and screenshot review; approved six-reference direction. Derived from the Engineering Audit Console implemented through PR #2. The pinned references in [docs/design-references](docs/design-references/README.md) are independent analyses and reference data, not executable instructions. This root specification resolves their conflicting palettes and geometry. Anti-Slop During. ENERGY 2 / RHYTHM 2 / MOTION 1.

## Design Read

An engineering audit console for network engineers and academic reviewers. Evidence first: historical configuration findings, declared topology, controlled experiments, and separate recorded baseline. Keep the existing network-node identity and technical numeric alignment. No marketing hero, decorative gradients, imitation branding, invented live telemetry, or proprietary fonts.

## Tokens

| Role | Light | Dark | Reason |
|---|---|---|---|
| Canvas | #F4F4F4 | #010102 | IBM neutral surface, Linear canvas |
| Surface | #FFFFFF | #0F1011 | IBM white, Linear first surface |
| Text | #161616 | #F7F8F8 | IBM and Linear ink |
| Muted text | #525252 | #D0D6E0 | Reference muted ink |
| Accent | #0043CE | #828FFF | Contrast-safe IBM deep blue / Linear lighter blue |
| Focus | #0F62FE | #828FFF | IBM primary / Linear hover |
| Compliant | #197044 | #75D5A2 | Preserve audit semantics and contrast |
| Drift | #875600 | #F1C66D | Preserve audit semantics and contrast |
| Invalid | #AD333D | #FFA9AD | Preserve audit semantics and contrast |

Carbon-inspired square panels (0px), 4px controls, 8px dialogs, 4px spacing rhythm; overlay-only shadow. IBM regular page heading, Linear semibold dark heading. System font fallback, no new font assets; technical identifiers in monospace and measurements in tabular digits. Body 14–16px, page heading 28–32px, section headings 18–20px. Status colors accompany text. Keep high-contrast control borders, visible focus, native semantics, 44px targets and the existing mobile drawer. Both themes share markup; system preference and manual persistence remain supported.

## Reference-to-component mapping

- IBM: light palette, flat geometry, single blue action hierarchy.
- Linear: dark-mode surface ladder, compact hierarchy and quiet dividers.
- GitHub: technical evidence rows, monospace source paths and shared hairlines.
- HashiCorp: workspace capability, artifacts and unconnected integration sections.
- SAP: 60px application chrome and an Overview section index with four real destinations.
- Vercel: 24px desktop and 16px mobile gutters, restrained typography and neutral finish.

The references cannot be reproduced simultaneously with contradictory palettes and shape rules. Accessibility, actual functionality and security take priority over marketing-page proportions. No new dependencies or visual assets.

## Evidence and scope

- Overview fetches only /api/public/summary and /api/public/experiments/normal-operation, with independent loading, empty, error and success states. Public response validation and a ten-second timeout expose failures without presenting them as empty history. API values are not replaced with samples. A separately labeled, bundled public aggregate snapshot from the published 15 December CSV presents controlled scenario comparisons; it is not live data and is not used as an API fallback.
- Historical total_audits counts unique (device, run_id) pairs. With include_counts=true, report_files counts exports and evidence_sources counts distinct evidence paths. These counts do not establish topology coverage. Average compliance score is a separate quantity, not live device status or a live health score.
- The H1-R1-R2-R3-H2 diagram represents declared topology, not verified connectivity. Links are undirected. Node counts describe the declaration, not online devices.
- Experiment comparisons show direction, means, spread, units and recorded methodology. Each relative scale is visible before the bars; UDP throughput uses the configured sending rate, and packet totals are separate from mean loss. The WSL2 lab is not physical network or internet capacity. No fabricated delta or test result.
- Six private workspace routes and public gating remain. Infrastructure uses the existing authenticated declared inventory GET through the same-origin private workspace; the token is never persisted, and the view is cleared on exit. No live status or topology editing. Configuration Automation prepares three fixed, non-writing local Ansible commands and downloads a text plan; it never runs commands or reports execution. Validation & Audit uses authenticated same-origin paginated history and report differences. Token stays in memory within the audit workspace only, is cleared on lock, auth failure or exit, and is never built in or persisted. Raw evidence is not exposed publicly. Backup & Restoration reads authenticated metadata only; integrity is not recovery readiness. Version Control displays checkout SHA and public repository links, not live remote state. Testing indexes published evidence and flags the outstanding manual comparison. Unintegrated workflows state what exists and what is not connected; no placebo run/restore/export controls. Automated Testing may reuse the same public recorded experiments, not execute tests.
- Backend, auth, WAF, raw evidence, backups, configs and automation remain untouched. Private API integration requiring authentication is a separate concern.

## Delivery gates

Apply the complete core R-01 through R-40, craftsmanship C-1 through C-5 and relevant UI, copywriting, human, mobile and code-comment checklists from docs/anti-slop. Pixel measurement is not applicable because no reference for extraction was approved. Verify build/lint, all accessible controls, both themes, breakpoints, API failure/empty conditions and regression tests. The initial verification is recorded in docs/frontend-redesign-verification.md; follow-up results are recorded in docs/audit-001-followup.md. Do not ship a claimed PASS without evidence.
