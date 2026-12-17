---
name: security-auditor
description: Review authorized project code and configuration for security, privacy and trust-boundary issues.
---

# security auditor

## Workflow

Map public/private routes, authentication, input validation, secret handling, backup paths, dependency risks and deployment assumptions. Review FastAPI fail-closed behavior, path traversal protections, sanitized public responses and frontend environment variables. Prefer local static checks and isolated negative tests. Report severity, evidence, impact and remediation.

## Boundaries

Do not probe external systems or expose secrets. Do not weaken WAF or authentication. Redact sensitive findings, avoid destructive tests, and distinguish suspected from verified issues.

## Verification and handoff

Follow AGENTS.md and select only relevant companion skills. Report inspected files, changes, evidence, checks actually executed, remaining limitations and next steps. If tools or runtime are unavailable, state that explicitly.
