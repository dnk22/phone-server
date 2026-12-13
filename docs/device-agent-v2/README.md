# Device Agent V2 — approved implementation program
Approved by project owner 2026-12-13. Baseline dev @ 63a3835498356aeaa0f6be3e620952fd59983f57. Implementation/acceptance pending.
Read in order:
1. [Architecture](architecture.md) — DA-00 decisions, source and deployment boundaries.
2. [Contracts](contracts.md) — identity, enrollment, protocol, telemetry, commands and Master.
3. [Roadmap](roadmap.md) — DA-00..DA-10, dependency order, deliverables and gates.
4. [Acceptance](acceptance.md) — installer, K20 migration, fresh-device tests and handoff.
These documents supersede V1 Agent design; no V1 compatibility, no dual protocol. Preserve existing data, SSH access, optional workloads, and unrelated features. Master runs on Mac now; only one logical Master deployment, optionally co-located with an Agent later. Execute all checkpoints in order, self-review, run gates and record real evidence/commits. Do not mark inaccessible hardware tests as passed. No deployment to main or public Internet. Update docs with justified design corrections and actual status.
