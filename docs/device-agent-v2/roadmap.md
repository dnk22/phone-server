# Device Agent V2 — implementation roadmap
Approved by owner 2026-12-13. Baseline 63a3835498356aeaa0f6be3e620952fd59983f57. Read architecture.md, contracts.md and acceptance.md before coding. DA-00.5 passed on macOS, V2 development acceptance recorded below; DA-00 is approved documentation. DA-00.5 is the approved local PostgreSQL prerequisite; read database.md.
## Execution
Start from latest dev. No V1 backward compatibility; replace both sides and remove obsolete code/config once replacements work. Preserve existing SSH/data/apps and current USB/LAN automation behavior. Functional-first, no empty layers/custom frameworks, no unrelated changes (Multimedia/Catalog/Subscription except minimal RBAC/nav integration). Do not expand scope. Record design corrections with rationale. Use feature branches per checkpoint or coherent batch; commit each checkpoint, self-review and run gates, merge to dev via repo workflow, main untouched, no force push. Codex may execute all approved checkpoints without repeated design approval. Continue independent tasks if blocked; report actual blockers. Update statuses and evidence as work progresses.
## Matrix
| ID | Scope | Depends on | Status |
|---|---|---|---|
| DA-00 | Architecture & contract | — | APPROVED (docs) |
| DA-00.5 | Master local PostgreSQL | DA-00 | PASS ([2026-12-13 evidence](database.md#validation-evidence)) |
| DA-00.5.1 | Postgres.app migration | DA-00.5 | PARTIAL PASS ([shared EDB retained](database.md)) |
| DA-01 | Agent Foundation | DA-00 | PASS |
| DA-02 | Master Enrollment & Registry | DA-00.5 | PASS |
| DA-03 | Connection & Protocol | DA-01, DA-02 | PASS |
| DA-04 | Device Health & Network | DA-01, DA-03 | PASS |
| DA-05 | Core Service Management | DA-01, DA-03 | PASS |
| DA-06 | Termux Deployment | DA-04, DA-05 | PARTIAL PASS |
| DA-07 | Master API Integration | DA-02, DA-03, DA-04, DA-05 | PASS |
| DA-08 | Web Master | DA-07 | PASS |
| DA-09 | K20 Migration | DA-06, DA-07; full acceptance DA-08 | PASS |
| DA-10 | Fresh Device Deployment | DA-06, DA-08, DA-09 | BLOCKED |
DA-00.5 and DA-01 are technically independent; owner requests DA-00.5 execution first as a standalone checkpoint, then resume DA-01 onward. DA-02 starts after DA-00.5. DA-04/05 and DA-06/07 can proceed in parallel once dependencies complete. Early K20 CLI testing before UI allowed.
## DA-00 — Architecture & Contract
Approved scope/boundaries, source layout, identity/enrollment, protocol, Master ownership, deployment and acceptance. Re-audit latest dev and finalize exact schemas/DB boundary in docs before code. Gate: no ambiguity about single Master, outbound-only Agent, core-only defaults.
## DA-00.5 — Master local PostgreSQL
Replace hosted Supabase DB with the already installed native self-hosted PostgreSQL on current Master Mac. Use the dedicated phone-server cluster, preferred configurable port 5433, separate PGDATA and service; reuse the tested 5433 instance if suitable. Leave shared 5432 untouched. PostgreSQL is an independently OS-managed service; BE start/stop/restart never controls its lifecycle. See [database.md](database.md) for the full implementation and acceptance gate. Fresh local schema via Alembic and existing seed/admin/catalog flow; no mandatory data import, no modification of remote DB, no PostgreSQL dependency for Agent-only nodes. Gate: dedicated init/service/port isolation, actual local DB, frontend login, migrations/schema, API/RBAC/auth smoke, restart persistence, backup/restore and no Supabase runtime dependency. Must pass before DA-02.
## DA-00.5.1 — macOS lifecycle
Postgres.app owns the migrated Phone Server instance. The former project LaunchAgent is retired. EDB removal remains blocked pending authorized inventory and verified backups of the separate 5432 service. See [database.md](database.md).
## DA-01 — Agent Foundation
Refactor toolkit into feature modules, config/logging/errors, entrypoint, persistent installation identity, platform probes, dependency audit (native Android/Bionic), unit test foundation. Reuse correct existing collectors. Gate: config/identity/restart/update/malformed state/distinct ID tests, secret redaction, Termux native import/entrypoint smoke (hardware portion marked blocked if unavailable), no mandatory Debian.
## DA-02 — Master Enrollment & Registry
Persistent node inventory and credentials in existing PostgreSQL/Alembic, scoped enrollment, per-Agent auth/revoke, canonical ID and USB/Agent reconciliation. Single owner for persistence. Replace shared V1 credential, separate live presence from durable inventory. Gate: isolated migration and integration tests for enrollment/retry/replay/expiry/revoke, duplicate ID, untrusted hardware ID, Master restart, USB+Agent dedup/removal, offline records. No destructive reset of real DB.
## DA-03 — Connection & Protocol
Versioned typed WS messages, configured origin and same-origin WS path, authentication, handshake, heartbeat, expiry, duplicate sessions, reconnect backoff+jitter, cleanup. Update env/Makefile/docs both sides. Gate: loopback/LAN smoke, wrong auth, ready before online, stale session ignored, Master restart, malformed frames/timeouts, no credential leakage. WAN TLS config only, no public deployment.
## DA-04 — Device Health & Network
Reuse/refactor collectors; independent periodic collection/cache while offline. Metadata, CPU/RAM/storage/battery/temp/uptime, interfaces/IP/SSH endpoint/capabilities. Unknown values explicit. Gate: /proc/dumpsys fixtures, permission unavailable, CPU first sample, storage cadence, network changes/stale snapshots, actual K20 readings where accessible, no root for metrics, health response regression.
## DA-05 — Core Service Management
runit adapter, supervisor/device-agent/sshd status, SSH local probe, boot config, bounded core logs, allowlisted SSH restart; local status/recovery independent of Agent/Master. Separate desired/enabled from observed. Gate: status/error/timeout/allowlist/log tests and real runit lifecycle/crash/manual stop/recovery smoke. No custom watchdog or app management.
## DA-06 — Termux Deployment
Reusable deploy/device-agent/termux installer/update/uninstall/bootstrap/definitions/shortcuts. Native runtime, private venv/state, key-only SSH, foreground runit, Boot/Widget, manifest/backup/rollback. Idempotent, preserve existing keys/identity/apps, support pre-provisioned Termux and documented ADB staging. Gate: shell validation/preflight, repeat install/update/uninstall on controlled target, no optional packages, no duplicate services, existing SSH recovery verified. See acceptance.md.
## DA-07 — Master API Integration
Core API node list/detail, health/network/core status, logs, SSH restart via RBAC and internal Automation dispatch. Correlation/deadline/timeout/target binding/audit, permission definitions and catalog sync. Gate: unauthorized/offline/timeout/invalid commands, log path/size, revoked credentials, no exposed internal routes, existing Automation list/detail/stream regression.
## DA-08 — Web Master
Infrastructure > Overview, Nodes; detail tabs Overview, Health, Services, Network, Logs. Automation > Devices/Workflows remains; same canonical identity. Show online/offline/last_seen, stale/unavailable metrics, version/capability/core status, permitted log/restart actions. Reuse FE components/query/nav/RBAC, poll Master initially. Gate: lint/typecheck/build and focused tests, online/offline/unknown UI smoke/screenshots, permission/errors and stream control regression.
## DA-09 — K20 Migration
Audit actual HS-03 runtime; adopt existing Termux/runit/SSH and scripts. Deploy V2 with Master on Mac; preserve Debian/TesterLab/toolchain, remove Core dependencies on PoC paths, optional services untouched. Real Wi-Fi SSH unplugged, recovery shortcuts, reboot/unlock, Agent/SSH crash, Master outage/reconnect, independent app, logs/UI, resource footprint and no duplicates. Gate: acceptance.md, actual evidence; report partial if unavailable.
## DA-10 — Fresh Device Deployment
Separate compatible clean Android without Debian/Node/PoC. Only supported provisioning + new installer; distinct enrollment and identity, multi-Agent coexistence, visible in Master, SSH, telemetry, boot/recovery, repeat install/update/uninstall on safe disposable target. Gate: reproducible fresh install, no optional dependencies, actual device evidence and manual prerequisites. No separate device = BLOCKED/PARTIAL; K20 is not substitute.
## Development acceptance

The owner approved V2 with shared EDB 5432 retained. Focused verification results are recorded in acceptance.md. DA-11 records the fix and the passing browser rerun. DA-06 still
requires a live uninstall on a disposable device. DA-09 passed the unplugged Wi-Fi SSH test. DA-10 requires a second compatible Android.
See [test results and remaining hardware gates](acceptance.md#v2-development-acceptance).

## Final
Run automated and physical gates, record actual results, versions/timings/commits/commands and exact remaining steps. No fake PASS. Future: Cloudflare, secure WAN SSH/ADB, optional application management, web terminal, build/AI orchestration, historical metrics. No multi-Master.

## DA-11 — P1 corrective review

After PR #3 merged, corrective branch `fix/device-agent-v2-p1` implements
confirmed USB identity reconciliation, backend stale-command protection and
auth browser test harness corrections. Status: **PASS**. Verified on the isolated test database and a real K20 with a disposable WSS enrollment and USB association. See [DA-11 evidence](acceptance.md#da-11-validation-on-13-december-2026-ict). DA-06 live uninstall
and DA-10 separate-device acceptance remain outstanding; no new feature
scope or hardware PASS is implied.

## DA-12 — Enhanced Device Telemetry

Owner-approved scope: native RAM audit, explicit opt-in root probe/fallback
for CPU and battery, charging status correction for Agent and ADB, expanded
battery/memory API contract and Web fields, focused tests and K20 acceptance.

| Item | Status |
| --- | --- |
| DA-12.1 RAM path audit, validation and diagnostics | PASS — native RAM verified, prior missing value did not reproduce |
| DA-12.2 Local root opt-in and capability | PASS |
| DA-12.3 CPU root fallback | PASS |
| DA-12.4 Battery root fallback | PASS |
| DA-12.5 Charging semantics, API expansion and Web | PASS |
| DA-12.6 Regression and K20 acceptance | PASS — owner-approved 60-second observation |

Base dev fe797b7 includes merged UI PR #5. No new database migration,
privileged Agent service, SSH configuration change, or new dependency.
Core OpenAPI and the isolated test suite passed. K20 Wi-Fi telemetry, root-disabled regression and live browser verification are recorded in [acceptance.md](acceptance.md#da-12-results-on-13-december-2026-ict).

## DA-13–DA-15 — Unified Infrastructure and full provisioning
Approved 2026-12-14 by owner. Detailed normative specification: [DA-13–15](da-13-15-unified-infrastructure.md). [HTML design](design/nodes-deployment-reference.html).
One feature branch from latest dev, coherent checkpoint commits and one PR. Execute sequentially without further design approval; keep safe independent work moving on blockers. No automatic merge. These are APPROVED, not implemented or accepted.

| ID | Scope | Dependency | Status |
|---|---|---|---|
| DA-13.1 | Registry and identity | DA-12 | PARTIAL PASS |
| DA-13.2 | USB + Agent presence | DA-13.1 | PARTIAL PASS |
| DA-13.3 | Unified telemetry | DA-13.2 | PARTIAL PASS |
| DA-13.4 | Streaming migration | DA-13.2 | PASS |
| DA-13.5 | Nodes HTML UI | DA-13.3/4 | PARTIAL PASS |
| DA-13.6 | API/RBAC/acceptance | DA-13.5 | PARTIAL PASS |
| DA-14.1 | Artifact/release manifest | DA-13 | PASS |
| DA-14.2 | Android preflight | DA-14.1 | PARTIAL PASS |
| DA-14.3 | Termux bootstrap | DA-14.2 | PARTIAL PASS |
| DA-14.4 | Full installer/enrollment | DA-14.3 | PASS (Mi 8 Lite, recovered deployment) |
| DA-14.5 | Persistent deployment job engine | DA-14.2–4 | PARTIAL PASS |
| DA-14.6 | Manual confirmation gates | DA-14.5 | PARTIAL PASS |
| DA-14.7 | Deployment modal/live logs | DA-14.5/6 | PARTIAL PASS |
| DA-14.8 | Fresh-device physical acceptance | DA-14.7 | PARTIAL PASS |
| DA-15.1 | Update | DA-14 | PARTIAL PASS |
| DA-15.2 | Repair | DA-14 | PARTIAL PASS |
| DA-15.3 | Rollback | DA-15.1 | PARTIAL PASS |
| DA-15.4 | Uninstall | DA-14 | PARTIAL PASS |
| DA-15.5 | Lifecycle acceptance | DA-15.1–4 | PARTIAL PASS (live missing-artifact Repair / disposable lifecycle) |

Order is logical dependency, not a mandate to implement a complete installer before designing job persistence. Define exact contracts early and integrate incrementally. Do not rewrite historical PASS or outstanding DA-06/DA-10 gates without actual evidence.

See [physical observations and verification](acceptance.md#da-1315-verification-record) for fixture boundaries, hardware blockers and remaining work.

## DA-13–15-FIX — Final Implementation & Acceptance (PR #7)
Implementation on the same branch. FIX-01/02/03/04/05/07 code changes landed
with regression tests; FIX-06 was already implemented agent-side (opt-in
`AGENT_ROOT_TELEMETRY`, default off, persisted in `agent.env`). FIX-08
physical acceptance is **BLOCKED / Waiting for User**: the Mi 8 Lite is
USB-connected (Termux + Widget present, Boot missing, no root, 58%), but
the Master stack is not running and the dev DB is not yet at migration
0015. Full deploy needs operator action at Android first-launch and
Play Protect prompts. See [acceptance.md](acceptance.md#da-1315-fix-results).

## DA-13–15-FIX2 — Physical recovery (2026-12-21)

Mi 8 Lite completed the four-phase CMS install job after physical Android
approval and recovery of the previous partial Termux setup. Native Agent
enrollment, pinned key-only SSH, services, and live telemetry verified.
OpenSSH 10.6 banner/capitalization and macOS known-hosts path fixes passed
regression tests. Explicit stock sshd adoption now calls runit up; the new
installer pin passed disposable lifecycle tests. Live Repair completed with
the regenerated reviewed manifest, including restoration of a controlled
missing managed helper. Boot/unlock PASS after the owner enabled MIUI
Autostart; the owner also set Termux Battery saver to No restrictions,
followed by a 120-second screen-off observation and verified Wi-Fi SSH.
The distinct-release update, rollback and physical uninstall gates remain
open. See the latest
[FIX2 evidence](acceptance.md#da-1315-fix2-results).
