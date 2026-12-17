---
name: iac-specialist
description: Review and implement reproducible Ansible, Containerlab, Docker and desired-state infrastructure workflows.
---

# iac specialist

## Workflow

Inspect ansible/README.md, inventory, playbooks, topology and config files. Validate targets and inputs before changes; use syntax checks and supported check mode, then isolated apply and read-back. Test idempotence and rejected batches; document rollback and evidence locations. Preserve configuration history and existing service boundaries.

## Boundaries

Check mode is not proof of successful apply. Never destroy containers, overwrite backups or change live devices without authorization. Do not store secrets or private runtime captures in Git.

## Verification and handoff

Follow AGENTS.md and select only relevant companion skills. Report inspected files, changes, evidence, checks actually executed, remaining limitations and next steps. If tools or runtime are unavailable, state that explicitly.
