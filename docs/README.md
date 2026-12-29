# Documentation map

Start at [AGENTS.md](../AGENTS.md), [Project overview](project/overview.md), [Architecture](project/architecture.md), then [Execution harness](engineering/harness.md). These are the default read set. [graph.json](graph.json) is the machine-readable index (not executable configuration). Load only the domain(s) touched by the task.

## Route by task

| Task | Graph domain | Primary documents / implementation |
| --- | --- | --- |
| Project orientation, deployment shape, service split, WAN | project / stream | [Architecture](project/architecture.md), [Stream service](../backend-master/services/stream/README.md), [Automation README](../backend-master/services/automation/README.md), [stream contract](../shared/contracts/screen-stream/README.md) |
| Connectivity, Master identity, USB/LAN/WAN, optional extension setup | connectivity / extensions | [Approved CE contract](project/connectivity-extensions.md), [execution task index](../execution/README.md), [V2 contracts](device-agent-v2/contracts.md) |
| Service boundary, deployment profile, failure behavior, design decision | system-design | [Architecture](project/architecture.md), [system design skill](../.agents/skills/phone-server-system-design/SKILL.md) |
| Host readiness, service lifecycle, networking/ingress, recovery | infrastructure | [infrastructure skill](../.agents/skills/phone-server-infrastructure/SKILL.md), [Architecture](project/architecture.md) |
| Auth/permission, secrets, public exposure, trust boundary or security review | security | [security skill](../.agents/skills/phone-server-security/SKILL.md), [Architecture](project/architecture.md) |
| Task planning/review/handoff | harness | [Execution harness](engineering/harness.md), [checkpoint skill](../.agents/skills/phone-server-checkpoint/SKILL.md) |
| Agent runtime, health, enrollment, boot, SSH, provisioning | agent | [V2 architecture](device-agent-v2/architecture.md), [contracts](device-agent-v2/contracts.md), [provisioning extension](device-agent-v2/da-13-15-unified-infrastructure.md), [Termux guide](../deploy/device-agent/termux/README.md) |
| Core API, RBAC, catalog, identity, jobs, Automation integrations | core / automation | [Core README](../backend-master/fast-api/README.md), [V2 contracts](device-agent-v2/contracts.md), [provisioning extension](device-agent-v2/da-13-15-unified-infrastructure.md) |
| PostgreSQL/migration/backup | database | [DB decisions](device-agent-v2/database.md), [DB deployment guide](../deploy/postgresql/README.md) |
| FE navigation, Nodes, media or viewer | web | [Web README](../web/README.md), [DA-13–15 UI specification](device-agent-v2/da-13-15-unified-infrastructure.md), [HTML reference](device-agent-v2/design/nodes-deployment-reference.html) |
| Node.js runtime, WebSocket/binary IO, producer/gateway resources | nodejs / stream | [Node.js skill](../.agents/skills/phone-server-nodejs/SKILL.md), [stream contract](../shared/contracts/screen-stream/README.md) |
| UI layout, components, visual or accessibility review | ui-design / web | [UI design skill](../.agents/skills/phone-server-ui-design/SKILL.md), [HTML reference](device-agent-v2/design/nodes-deployment-reference.html) |
| Skill research, selection, provenance or prompt-injection review | skill-curation | [Skill curation](engineering/skill-curation.md), [Harness](engineering/harness.md) |
| Multimedia | multimedia | [Multimedia README](../backend-master/services/multimedia/README.md), [Core README](../backend-master/fast-api/README.md) |
| Existing checkpoint status and hardware evidence | evidence | [V2 program](device-agent-v2/README.md), [roadmap](device-agent-v2/roadmap.md), [acceptance](device-agent-v2/acceptance.md), [PR #8 cleanup](external-runtime-removal.md) |

## Graph semantics

Graph node IDs are stable human-readable keys; each node points to an existing repository-relative path. Domain nodes anchor source directories; document nodes distinguish authority, reference and evidence. The `routes` maps task domains to a compact set of required, conditional and evidence nodes; the graph edges give relationships:

- `requires`: read prerequisite authority/workflow, not all descendants.
- `uses_skill`: load domain-specific procedure.
- `specifies`: detailed normative boundary for that domain.
- `implements`: related implementation/deployment source root.
- `contains`: current source/process grouping; not a target service boundary.
- `integrates_with`: explicit technical relationship (not necessarily a mandatory deployment dependency).
- `references`: implementation guide or design, conditional on scope.
- `evidenced_by`: historical results; load when checking acceptance or status, not default.
- `supersedes`: explicit scoped decision correction; does not erase old records.

For multi-domain changes, combine routes and deduplicate. Required nodes are loaded for the chosen route; conditional nodes only when their subject is in scope. Add system-design for changed service/data/protocol boundaries; infrastructure for host/lifecycle/network changes; security for changed authentication, authorization, externally influenced data or exposure; nodejs for Gateway/Producer runtime changes; ui-design for layout, interaction or accessibility. Do not load the source register on ordinary coding tasks. The route gates apply to the affected scope, not all possible hardware or environments. Read each linked authority once, inspect actual code, and use the execution loop. The graph is a navigation aid, not a replacement for repo-wide dependency search. No vector DB, runtime graph service or external tools required.

## Historical documents

The DA-00 through DA-15 program, original plans and later acceptance evidence are retained under [device-agent-v2/](device-agent-v2/README.md). Some statements describe original plans (e.g. historic workflow menus or deployment scope); project-level overview/architecture and approved scoped deltas govern current intent. The [external runtime cleanup](external-runtime-removal.md) captures PR #8. Do not rewrite past PASS or infer current hardware state from historical evidence.

Keep module READMEs beside implementation; central project docs describe ownership and intent, not duplicated command inventories. Update graph and skill pointers when an authority/path changes.
