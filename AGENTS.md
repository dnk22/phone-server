# Phone Server — agent entrypoint

## Start here

1. Inspect the active branch, worktree status and latest relevant integration ref. Do not overwrite user work.
2. Read [Project overview](docs/project/overview.md) and [Architecture](docs/project/architecture.md) for project intent and non-negotiable boundaries.
3. Follow [Execution harness and verification loop](docs/engineering/harness.md) for every change, including docs-only tasks.
4. Select only the affected domain via [Documentation graph](docs/README.md) and its [machine-readable edges](docs/graph.json). Load the routed skill and normative sources; inspect the corresponding code before implementation. Do not read all historical evidence by default.

## Authority and safety

- Owner-approved scope and the current project architecture govern work; checkpoint specifications govern their domain, with explicitly approved deltas taking precedence. Historical roadmaps/evidence document what happened, not new authorization. If code and current contracts conflict, identify the discrepancy instead of silently expanding scope.
- Single logical Master; many outbound Agents. Do not assume every node needs a Master stack or every service is deployed. USB/LAN streaming is not WAN streaming. Do not expose internal services, raw ADB, SSH or PostgreSQL publicly.
- Protect device identity, keys, data, unrelated services and recovery paths; no generic remote shell/package-manager API, default root, disabled TLS/SELinux/auth, secret leakage, or destructive real-device/DB action without explicit target-specific authorization.
- main is production; dev is integration. Use a scoped branch and PR, no force-push or self-merge unless explicitly requested. Do not continue into future checkpoints just because a roadmap mentions them.
- Never claim runtime/hardware acceptance from static builds, fixtures or merge status. Record unavailable checks honestly; only the owner can accept open manual gates or scope changes.

## Domain skills

Follow the graph routes, not all skills at once: checkpoint (execution), fastapi, postgresql, device-agent, web, streaming. Skills are repo-local procedures; substantive decisions belong in the linked documentation. Keep docs, graph and skill pointers consistent when paths or ownership change.
