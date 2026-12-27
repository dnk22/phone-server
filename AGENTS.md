# Phone Server — repository instructions

## Work from the current repository
- Read the current branch, git status, relevant README, implementation docs and actual code before changes. Do not assume a proposed architecture is already deployed.
- For Device Agent V2 and PostgreSQL work, start with docs/device-agent-v2/README.md, roadmap.md, architecture.md, contracts.md, database.md and acceptance.md as relevant. Approved specifications supersede legacy design only in the checkpoint being implemented.
- Complete the requested checkpoint only; do not automatically start later checkpoints. Use the local project skills in .agents/skills/ for the applicable workflow.
- main is production; dev is integration. Work on the requested feature branch/PR, preserve user changes, avoid unrelated edits, no force-push, no automatic merge unless explicitly requested. Keep commits scoped and update evidence/status in docs.

## Approved DA-13–DA-15 execution program
- Read docs/device-agent-v2/da-13-15-unified-infrastructure.md and design/nodes-deployment-reference.html. These supersede older Agent-only inventory, menu and no-provisioning rules only within the approved program.
- Owner explicitly authorizes Codex to implement DA-13, DA-14 and DA-15 consecutively on one integration feature branch from latest dev, with checkpoint commits/evidence and one PR; no repeated design approval, no automatic merge. Continue independent safe work if blocked. Actual destructive actions still require explicit approval.
- Infrastructure = unified USB/Agent inventory, embedded stream and Screen Streaming menu; The retired external-editor workflow pages are removed by the separately approved runtime cleanup; preserve all other Automation functionality. Reuse registry, stream engine and installer. Primary UI status Online/Offline, independent Agent state and per-action transport/authorization.
- Only scoped Master-controlled, fixed artifact provisioning/lifecycle is allowed: durable jobs, exclusive device target, verified manual gates, bounded/redacted logs and safe resume/cancel. No generic remote shell/package manager or untrusted artifact execution. Native non-root runtime, trusted signed packages, no permission bypass, no secrets in shared storage/logs/browser.
- Fresh USB phone is the deployment test target; verify its identity and recovery first. K20 existing SSH, Agent, identity and workloads are protected. No assumption that a new phone is rooted, disposable or network reachable. Do not claim physical PASS until observed.

## Architecture invariants
- Single logical Master, many outbound headless Agents. Master can move hosts or coexist with an Agent; no election, HA or cluster of Masters.
- Web -> Core FastAPI authorization/public API -> internal services. Agent initiates enrollment/authenticated WS; no Agent Web UI or inbound HTTP API. Never expose internal Automation/Gateway, raw ADB or PostgreSQL publicly.
- Dedicated local PostgreSQL cluster for Master (5433 preferred/configurable), private PGDATA and loopback. Postgres.app alone owns lifecycle on macOS. Keep only status and logical archive utilities in the repo. Use the native service manager on other hosts. BE does not manage DB lifecycle. Never touch other clusters (including existing 5432) to satisfy this project. Supabase migration is a clean local schema + seed; do not modify remote DB or add fallback.
- Agent Core on Termux native: Python, OpenSSH, runit (device-agent and sshd only by default), health/network/logs, boot/recovery. Debian, Node, databases, Master and other apps are optional. Keep OS supervisor separate from Agent. No arbitrary shell commands, default root, custom supervisor or unnecessary runtime.
- Use shared canonical device identity and current approved V2 protocol; preserve existing USB/LAN streaming and unrelated functionality. WAN presence does not imply WAN ADB access.

## Engineering
- Prefer straightforward feature modules, small functions, typed inputs/outputs, explicit errors and bounded timeouts. Classes for stateful lifecycle only; avoid speculative abstractions. Reuse existing components/helpers and conventions. No V1 compatibility layer for the approved Agent V2 refactor; preserve real data and SSH access regardless.
- Python: use existing venv and dependency conventions; no blocking IO in async loops. Node/FE: inspect packageManager, lockfiles and Makefile; use the actual project scripts and resolve mismatches deliberately rather than mixing package managers/rewriting locks.
- Keep API schemas, permission definitions, catalog, navigation and generated OpenAPI in sync. Never edit generated OpenAPI manually. Validate all untrusted inputs and access at the server boundary.
- Do not add secrets, private SSH keys, real env files, DB dumps/data, tokens or sensitive logs to Git. Never disable TLS verification, SELinux or authentication to pass tests. Use isolated DBs and disposable credentials for tests.
- Before any interruptive device/DB action verify the exact target and recovery path; do not restart unrelated services, wipe data, change router or uninstall sole SSH access. Ask for physical/admin assistance only for real blockers; continue safe independent work.

## Verification and handoff
- Run focused unit, integration, contract and regression tests appropriate to changes; read actual commands in package.json/Makefile/README. Run real hardware/service checks when task requires them and access exists. Report PASS/FAIL/BLOCKED/NOT RUN with commands and evidence; never infer a physical PASS from mocks.
- Update roadmap, relevant docs and PR summary with actual implementation, decisions, tests, remaining limitations and exact run/rollback commands. No claims of deployment merely because code compiles.

## Project skills
- phone-server-checkpoint: planning, implementation, review, evidence and handoff.
- phone-server-postgresql: local dedicated cluster, migrations, backups, lifecycle.
- phone-server-fastapi: Core/Automation APIs, persistence, auth/RBAC and contracts.
- phone-server-device-agent: Termux runtime, enrollment/WS, runit, SSH, installers and physical tests.
- phone-server-web: React/Vite/TanStack dashboard, UI and contract tests.
- phone-server-streaming: ADB/scrcpy, producer, gateway and WebCodecs regression.
