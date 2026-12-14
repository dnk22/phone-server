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

## DA-13–DA-15 approved batch
Read the normative DA-13–15 spec and HTML design linked from V2 README. Execute the three checkpoints in dependency order on one feature branch, commit/evidence each stage and open one PR to dev; no self-merge. Do not stop between checkpoints for design approval. A hardware/manual/destructive blocker is not blanket authorization: request only the actual needed owner action, continue independent safe work. Keep APPROVED, IMPLEMENTED, PASS/PARTIAL/BLOCKED distinct; record actual new-phone acceptance and do not use K20 as substitute.
