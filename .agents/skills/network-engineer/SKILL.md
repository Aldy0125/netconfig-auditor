---
name: network-engineer
description: Diagnose and validate FRR, OSPF, addressing, routing, connectivity and network experiments.
---

# network engineer

## Workflow

Inspect topology, desired configuration and existing integration guides. Establish baseline interfaces, routes, neighbors and bidirectional reachability using read-only commands where available. Distinguish management and data planes; verify OSPF adjacency and route installation separately. For faults, use disposable isolated labs, define detection and recovery windows, and retain negative controls.

## Boundaries

Never mutate active routers without explicit scope. Do not infer live connectivity from a manifest. Report units, direction, sample count and evidence paths; distinguish virtual throughput from physical capacity.

## Verification and handoff

Follow AGENTS.md and select only relevant companion skills. Report inspected files, changes, evidence, checks actually executed, remaining limitations and next steps. If tools or runtime are unavailable, state that explicitly.
