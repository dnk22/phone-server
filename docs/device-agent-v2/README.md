# Device Agent V2 — approved implementation program

For current project-wide intent and workflow, start at [project overview](../project/overview.md), [architecture](../project/architecture.md) and [execution harness](../engineering/harness.md). This document retains the original domain program and authorization history, not a new task admission.
Approved by project owner 2026-12-13. Baseline dev @ 63a3835498356aeaa0f6be3e620952fd59983f57. DA-00.5 passed on macOS. DA-00.5.1 migrated Phone Server to Postgres.app with shared EDB removal pending. See the roadmap for V2 development acceptance and outstanding physical gates.
For work on this V2 program, read the relevant sources in order (not a default read set for unrelated tasks):
1. [Architecture](architecture.md) — DA-00 decisions, source and deployment boundaries.
2. [Contracts](contracts.md) — identity, enrollment, protocol, telemetry, commands and Master.
3. [Master local PostgreSQL](database.md) — DA-00.5, replace Supabase-hosted DB on Master Mac before enrollment/inventory.
4. [Roadmap](roadmap.md) — DA-00..DA-10, dependency order, deliverables and gates.
5. [Acceptance](acceptance.md) — installer, K20 migration, fresh-device tests and handoff.
These documents supersede V1 Agent design; no V1 compatibility, no dual protocol. Preserve existing data, SSH access, optional workloads, and unrelated features. Master runs on Mac now; only one logical Master deployment, optionally co-located with an Agent later. Execute all checkpoints in dependency order (including DA-00.5), self-review, run gates and record real evidence/commits. Do not mark inaccessible hardware tests as passed. No deployment to main or public Internet. Update docs with justified design corrections and actual status.

## Approved extension — DA-13–DA-15 (2026-12-14)
[Unified Infrastructure and full provisioning specification](da-13-15-unified-infrastructure.md) is the approved delta to the historical V2 decisions, including [Nodes and deployment HTML design](design/nodes-deployment-reference.html). Read this before implementing DA-13 onward. Owner authorizes continuous checkpoint execution on a feature branch through DA-15, one PR to dev, no self-merge. Fresh USB Android is provided for acceptance; K20 is protected. Historical results are unchanged.
