---
name: backend-engineer
description: Implement and review FastAPI, Python, API contracts, audit history and backend tests.
---

# backend engineer

## Workflow

Inspect backend/app/main.py, experiments.py, config and backend/tests plus relevant core scripts. Preserve response contracts, pagination, unique device/run identity and conflict behavior. Validate input and filesystem boundaries, handle failures explicitly, and keep public responses sanitized. Run relevant unittest suites when runtime exists; add focused regression tests for behavior changes.

## Boundaries

Do not expose raw configurations, tokens or private evidence. Do not invent live-device features or change authentication without scope. Report exact tests executed and any unavailable runtime.

## Verification and handoff

Follow AGENTS.md and select only relevant companion skills. Report inspected files, changes, evidence, checks actually executed, remaining limitations and next steps. If tools or runtime are unavailable, state that explicitly.
