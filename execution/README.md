# Execution workspace

The CE execution plan and per-phase handoff live here, not in project docs.

- [Roadmap and admission state](roadmap.md): sequence, integration status, next eligible task.
- [CE-01 acceptance](tasks/CE-01-acceptance.md): finish evidence for existing PR #12, not another implementation phase.
- [CE-02](tasks/CE-02.md), [CE-03](tasks/CE-03.md), [CE-04](tasks/CE-04.md), [CE-05](tasks/CE-05.md), [CE-06](tasks/CE-06.md), [CE-07](tasks/CE-07.md): self-contained task handoffs for an authorized agent.

Read root AGENTS.md, the [harness](../docs/engineering/harness.md), [CE architecture contract](../docs/project/connectivity-extensions.md), then the single assigned task and the routed graph sources. Do not read all tasks or all skills on each run. The task is scope authorization, not proof of integration or permission for destructive device actions. Normative architecture, API, security and long-lived contracts stay in docs; execution status, task-specific gates, evidence and remaining work stay under execution.

## Local agent execution loop

1. Verify latest dev and clean worktree; do not consume unmerged work or overwrite operator changes. Check the assigned task's entry conditions; stop if missing.
2. Create a scoped branch. Read only relevant existing files and required skills. Record actual base and decision.
3. Implement the numbered work packages in order; add targeted unit/regression tests in the same patch. Run commands, inspect exit codes, fix in-scope failures. Use isolated fixtures and approved test DB only; no secrets, live-device changes, service stops or provider account changes without explicit authorization.
4. Keep context bounded: checkpoint after each work package with changed paths, test command/result, next TODO and any blocker in the task's evidence section or PR; do not paste full logs into context. Re-open the task after context compaction. Never infer PASS from missing logs.
5. Playwright/Vitest browser suites run on GitHub Actions for affected PR candidates before merge and after integration into dev/main; local agent must **not** download Chromium, run browser suites or spend further time debugging local Chromium. Author appropriate browser regressions for CI and run unit/regression, typecheck/build/contract checks relevant to the patch. Node-only frontend unit tests must not load the browser-enabled Vitest config; establish a separate unit config if needed. Record PR candidate browser evidence and integrated SHA evidence separately. Do not merge an affected PR with failed/pending required CI; do not claim integrated browser PASS from PR evidence alone.
6. Submit PR against dev with scope, candidate SHA, tests, unresolved integration/CI/owner gates and rollback. Do not merge without instruction. If no GitHub access, provide branch/SHA and ready PR body; don't fabricate a PR. The owner assigns the agent and authorizes hardware/provider changes; local unit/regression and evidence collection may be performed by any assigned agent. Browser regression remains GitHub CI; owner accepts actual hardware/deployment results. Resume dependent phase only when predecessor meets recorded admission requirements.

For CE-07, follow its single integrated CE-00–06 + OPT-01–08 acceptance matrix and run only authorized verification; remediation requires a scoped owner-approved change. No model-specific assignment, and no full acceptance from fixture/CI alone.

For CE-01 acceptance, prior runtime candidate is fixed; historical CI evidence is unchanged. See its task. Status updates must not overwrite earlier evidence; record exact candidate and environment rather than treating prior merge as acceptance.
