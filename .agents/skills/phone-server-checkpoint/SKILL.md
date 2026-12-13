---
name: phone-server-checkpoint
description: Implement or review a Phone Server roadmap checkpoint, prepare commits or PR handoff, and record verified acceptance evidence without expanding scope.
---
# Checkpoint workflow
1. Read root AGENTS.md and git status/branch; inspect latest relevant commits, roadmap and checkpoint-specific docs. Distinguish approved design, implementation and real deployment. Do not overwrite local work.
2. Identify dependency gates, exact scope, affected modules and tests. Follow owner-approved decisions; record a design correction only if evidence requires it. Avoid unrelated cleanup, speculative compatibility and new dependencies.
3. Implement in small coherent changes. If reviewing, prioritize correctness, security, regressions and missing tests; cite file/line evidence.
4. Run the appropriate skill's checks, then focused regression and diff review. Hardware and service tests require real evidence; mark inaccessible steps BLOCKED or NOT RUN. Preserve recovery paths and existing workloads.
5. Update docs/device-agent-v2/roadmap.md and relevant acceptance evidence for the completed checkpoint. Include commands, counts, exit results, service/device observations, actual commit IDs and deviations. Do not mark PASS with unresolved mandatory gates.
6. Commit to the requested feature branch; update existing PR if asked, no automatic merge or scope expansion. Final report: status, implementation, tests, exact usage commands, blockers and rollback.
