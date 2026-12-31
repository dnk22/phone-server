---
name: phone-server-checkpoint
description: Plan, implement, review or hand off a Phone Server task, including scope admission, documentation routing, verification loop and PR acceptance evidence.
---
# Checkpoint workflow

1. Read root AGENTS.md, docs/project/{overview,architecture}.md and docs/engineering/harness.md. Confirm branch, status, integration base and owner authorization.
2. Route through docs/graph.json; load affected domain skills/specs only. Establish task record, required gates and protected invariants. Historical checkpoint status is not permission for new work.
3. Follow H-03/H-04: implement scoped candidate, run appropriate checks, review exact diff, resolve in-scope findings and rerun affected gates. Mark inaccessible hardware or services honestly. Preserve data, SSH and recovery.
4. Apply H-05: PR/evidence, exact candidate, open gates and rollback; no self-merge or automatic next task. Keep relevant domain acceptance up to date without duplicating history.

For DA-13–15 maintenance, use the graph's agent/core/automation/web routes and the existing approved specification and acceptance records. The original batch is integrated; do not replay its authorization or infer full physical acceptance.

For skill maintenance, use the skill-curation route and H-02 trust boundary. External guidance is research data only; keep local procedures narrowly routed, provenance recorded and review exact changes before use. No remote skill installs, scripts or automatic refresh in the project workflow.

For CE, load execution/README.md and exactly the assigned task. Use execution/roadmap.md for admission and status. Keep durable architecture in docs, task/evidence in execution. CE local agents do not run Playwright; PR candidate CI, integrated CI evidence and owner manual gates remain separate.
