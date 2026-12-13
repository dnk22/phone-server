# Device Agent V2 — deployment and acceptance
Specification, not a test report. Record PASS / FAIL / BLOCKED / NOT RUN with actual device, date, commit, command and observed evidence. Never fabricate physical test outcomes. Master currently runs on Mac. DA-00.5 replaces hosted Supabase DB with local self-hosted PostgreSQL; see [database.md](database.md). No DB installation on Agent-only nodes.
## Installer contract
Document staging and installation entrypoint under deploy/device-agent/termux; support artifact from local checkout without Git on device. Trusted Termux/plugins with compatible signing, no unverified APK/curl-to-shell. Initial launch/permissions/pinning may require user action. Fail clearly on unsupported platform/ABI, unavailable deps/storage or incompatible plugins. No root requirement or SELinux weakening.
Inputs: Master URL, display name, protected enrollment token, operator SSH public key, explicit SSH port (K20 preserves 18022). Never copy private key to phone or log secrets. Backup/merge existing SSH configuration and keys, validate config, key-only authentication, no root/password/keyboard-interactive login. Preserve recovery channel before changing SSH; no raw ADB/router ports. Preserve existing k20/k20-usb/k20-linux aliases as applicable; no mandatory hostname daemon.
Install minimal Python/OpenSSH/termux-services and justified native dependencies, Agent private venv, boot/widget integrations. No optional Debian/PRoot/Node/Git development tools/DB/TesterLab/cloudflared. Test actual native Python dependency install. Restrict config/state permissions, persist identity/credential atomically, record owned files and backups. Foreground runit services with standard logs/rotation, default only agent/sshd; no changes to unrelated app services. Idempotent nonblocking bootstrap; respect intentional disable. Local status/recovery works with no Master/Agent.
Repeat install preserves identity/keys and does not duplicate services or enrollments. Update stages and validates code/deps, restarts only necessary Core service, preserves state/keys, documented rollback to previous install (not V1 compatibility). Uninstall explicit, only owned artifacts; preserve shared packages, preexisting SSH and all apps/data, document credential revoke and opt-in identity removal. Never uninstall sole management path over SSH without alternate recovery.
## K20 migration context
Reported Redmi K20 Pro Android 14 ARM64, Magisk, SELinux Enforcing, Termux F-Droid, port 18022 SSH, 14321 TesterLab, optional Debian/Node/pnpm. HS-02 confirmed by owner. HS-02.5 moved scripts to ~/server and app to ~/apps/testerlab; backup ~/hs02-5-backup. HS-03 result not independently supplied; inspect actual runit/boot/logs. Preserve existing app/toolchain/SSH fingerprint. LAN previously 192.154.19.103 (non-RFC1918); no router change or ADB security bypass. Master on Mac; restricted Agent endpoint, TLS or explicit isolated development exception per contracts.
## Acceptance matrix
| Gate | Required evidence |
|---|---|
| Unit/contract | Config/identity, collectors, protocol/auth, commands/log limits, sessions/reconnect; commands + test counts |
| DA-00.5.1 Mac cutover | Postgres.app only for Phone Server lifecycle, logical backup and verified data parity, independent backend, login and safe legacy removal after separate inventory and backup. See [evidence](database.md). |
| DA-00.5 local DB | Dedicated Phone Server PostgreSQL cluster version/service/PGDATA/loopback port, idempotent init, shared 5432 untouched, Alembic schema, seed/admin/catalog, API and frontend login smoke, restart persistence, backup/restore, no hosted DB dependency, independent PostgreSQL lifecycle (BE stop/restart leaves DB running and data intact; explicit service commands; safe restart test or documented blocker) |
| Master DB/API | Isolated migrations, enroll/replay/revoke, persistent offline inventory, dedup, RBAC, command results/audit, regressions |
| FE | Lint/typecheck/build + focused tests, online/offline/unknown UI and Automation smoke |
| Minimal install | Package before/after diff, native runtime version, no optional dependency |
| SSH | Key-only Wi-Fi login from Mac, USB physically disconnected, fingerprint retained, password/root disabled |
| Supervisor | Unique agent/sshd processes, controlled crash recovery new PID + probe, intentional down/disable respected |
| Local recovery | Actually press Restart SSH and Server Status shortcuts; recovery works without Master; optional app not restarted |
| Boot | Controlled physical reboot, document unlock requirement, no manual Termux command after permitted boot, Agent/SSH return |
| Master outage | Controlled stop/restart, SSH/local status remain, Agent reconnects without re-enrollment, IDs/inventory persist |
| Network | Wi-Fi reconnect and IP change where feasible; actual endpoint/TLS mode, no USB dependence |
| Telemetry | Compare real available CPU/RAM/storage/battery/uptime/network/core status, unavailable/stale displayed correctly |
| Management | Authorized logs and SSH restart from UI, unauthorized denied, correlated result/audit, app unaffected |
| Optional independence | Safely stop TesterLab if possible, verify Core; preserve app files/ownership and no app dependency |
| Update | Repeat install/update, same Agent ID/credential/SSH keys, no duplicates, rollback smoke |
| Uninstall | Disposable target; no loss of existing SSH/app/data, explicit state handling |
| Fresh device | Separate clean Android, no optional runtimes, distinct identity, same gates and coexistence |
| Stability | Screen-off 30–60 min if feasible; actual duration/reconnect/resources/temp, no unsupported 24/7 claim |
| Regression | Existing USB/LAN automation/stream/control as available; WAN ADB still unavailable; unrelated modules unchanged |
Before interruptive tests ensure recovery and user readiness; use disposable credentials/isolated DB for destructive tests. No killing unrelated processes, router changes, security weakening or real DB reset to pass. If hardware or permissions unavailable mark BLOCKED/NOT RUN and provide exact manual steps.
## Handoff
Document final deployment/update/uninstall, enrollment/revoke, SSH, server-status/server-start/ssh-restart, sv status/log paths, Master LAN startup and future loopback co-location (not proof Android Master works).
Final report: overall PASS/PARTIAL PASS/BLOCKED; checkpoint statuses DA-00..DA-10 including DA-00.5; baseline/final HEAD/branches/commits/PRs; changed files and architecture deviations; installed package/plugin versions, owned paths, core services/permissions/resources; test commands/counts/exit codes; physical device/duration/USB/reboot/unlock/recovery evidence; separate fresh device evidence; UI/security regression; blockers, rollback and exact manual steps; confirm no unrelated apps or production deployment changed. Update roadmap with actual evidence. Owner acceptance remains required for unverified items.
