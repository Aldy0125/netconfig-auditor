# Agent Skills Inventory

This document records the agent skills installed for NetConfig Auditor, their upstream sources, intended use, and repository-specific boundaries.

## Discovery and routing

Codex discovers project instructions through the root `AGENTS.md` and project skills under `.agents/skills/`. Read `AGENTS.md` first; it routes each task to only the relevant skills.

The repository's approved UI direction remains `DESIGN.md` (Engineering Audit Console, Concept E, light and dark themes). Anti-Slop is a quality filter, not a replacement design system.

## Installed skills

| Skill directory | Upstream source | Use when | Repository-specific boundary |
| --- | --- | --- | --- |
| `antislop` and six companion skills | `docs/anti-slop/` in this repository | UI, copy, accessibility, responsive, code-comment, or reference-clone work | Follow the core's mode resolution and asset-approval rules. Keep the runtime copy under `.agents/` synchronized with the documented source. |
| `react-best-practices` | [Vercel Agent Skills](https://github.com/vercel-labs/agent-skills/tree/main/skills/react-best-practices) | Writing, reviewing, or refactoring React code; performance-sensitive rendering and data fetching | The app is React + Vite, not Next.js. Apply React/browser-relevant guidance only; do not introduce Next.js-only APIs or server-component patterns. `REFERENCE.md` is the compiled rule set. |
| `playwright-cli` | [Microsoft Playwright](https://github.com/microsoft/playwright/tree/main/packages/playwright-core/src/tools/skills/playwright-cli) | Browser interaction, visual inspection, exploratory checks, and Playwright test workflows | The skill files do not install the CLI, Playwright Test, browser binaries, or test infrastructure. Inspect the actual environment and existing test scripts first. |
| `frontend-app-builder` | [OpenAI Plugins](https://github.com/openai/plugins/tree/main/plugins/build-web-apps/skills/frontend-app-builder) | New frontend applications, major UI builds, or an explicitly requested full redesign | Use the existing approved `DESIGN.md` as the current design specification. Do not redesign unrelated routes or invent functionality. Small maintenance fixes do not require the full concept workflow. |
| `network-dashboard` | Project-specific skill derived from the current backend, frontend, network, automation, and evidence files | Dashboard work involving FRR/OSPF topology, audits, compliance, drift, backups, or TCP/UDP experiments | Treat the actual implementation as authoritative. Preserve public/private API boundaries and distinguish declared, historical, aggregated, and live-observed data. |
| `imagegen` | [OpenAI Skills](https://github.com/openai/skills/tree/main/skills/.system/imagegen) | Creating or editing bitmap assets when the requested design actually needs them | This project copy includes the built-in-tool workflow and shared prompt references only. The CLI fallback and its script are intentionally not installed. Follow Anti-Slop asset approval; do not generate assets just because the skill exists. |

## Stage 2 implementation notes

- Skills were added as instruction/reference files under `.agents/skills/`.
- The Vercel React Best Practices skill includes its compiled `REFERENCE.md`, plus README and metadata.
- The Microsoft Playwright CLI skill includes its `SKILL.md` and all ten linked reference documents.
- The OpenAI Frontend App Builder skill includes its `SKILL.md`, agent metadata, and website-concept reference.
- The project-specific Network Dashboard skill documents the actual API routes, topology manifest, audit/compliance formulas, backup verification/restoration boundaries, experiment evidence semantics, and safe dashboard implementation workflow.
- Its `imagegen` dependency is present with the built-in tool workflow and shared prompt references.
- No npm dependency, lockfile, Playwright config, browser binary, test file, or runtime service was added in this stage.

## Verification status

This stage verifies repository structure and instruction routing only. It does not claim that Playwright CLI is installed, that browser tests have run, or that lint/build passed. Those checks require an actual project runtime.


## Integration

Integrated onto main on 16 December 2026 without importing the frontend redesign. DESIGN.md describes the future target. Audit totals count unique device/run identities. Browser tools are installed separately from the application. See playwright-setup.md.

## Project engineering skills (17 December 2026)

These eight project-authored skills extend the existing twelve skill directories. They are instructions, not installed runtime tools or new permissions.

| Skill | Scope |
| --- | --- |
| [network-engineer](../.agents/skills/network-engineer/SKILL.md) | Diagnose and validate FRR, OSPF, addressing, routing, connectivity and network experiments. |
| [iac-specialist](../.agents/skills/iac-specialist/SKILL.md) | Review and implement reproducible Ansible, Containerlab, Docker and desired-state infrastructure workflows. |
| [github-manager](../.agents/skills/github-manager/SKILL.md) | Inspect repository state, prepare meaningful commits, review diffs and safely publish authorized changes. |
| [readme-auditor](../.agents/skills/readme-auditor/SKILL.md) | Audit README claims, setup instructions, project status, evidence and roadmap against current repository state. |
| [security-auditor](../.agents/skills/security-auditor/SKILL.md) | Review authorized project code and configuration for security, privacy and trust-boundary issues. |
| [backend-engineer](../.agents/skills/backend-engineer/SKILL.md) | Implement and review FastAPI, Python, API contracts, audit history and backend tests. |
| [academic-researcher](../.agents/skills/academic-researcher/SKILL.md) | Prepare evidence-based academic engineering reports, experiment analysis and technical references. |
| [skill-auditor](../.agents/skills/skill-auditor/SKILL.md) | Evaluate, design and maintain project agent skills and routing when skill gaps or conflicts are identified. |

Static structure and routing are checked during installation; agent runtime evaluation remains separate.
