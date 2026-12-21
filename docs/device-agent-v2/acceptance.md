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

## V2 development acceptance

13 December 2026 ICT. Integration branch `feat/device-agent-v2` from
`dev` at `9f634a7`. Owner approved V2 with shared EDB 5432 retained.
Phone Server used the Postgres.app 19 loopback cluster on 5433.
Both dev and isolated test databases reached `20261213_0010`.

| Gate | Result and evidence |
|---|---|
| Foundation and telemetry | Five Agent unit tests passed on Mac and native K20. K20 reported 2.8416 GHz maximum CPU frequency, 5,776,211,968 bytes usable RAM, 64 GB normalized storage tier and boot uptime. Termux could not read CPU usage or battery and temperature with its existing permissions. ADB independently reported 79% and 27.2 °C before reboot. |
| Master DB, API and protocol | Four Core tests passed against the isolated test DB. Covered RBAC, unknown inputs, invalid and expired invitations, claim retry, replay, revoke and same-installation reissue. Four Automation tests passed for malformed handshake, replacement, USB dedup, command timeout and ADB endpoint policy. Generated OpenAPI check passed with 69 paths and 107 schemas. |
| Development UI | Typecheck, ESLint and Vite build passed. Chrome signed in and retained auth on reload. Infrastructure loaded overview and details, read logs and restarted SSH with confirmation. Both operations returned HTTP 200. On 390 px viewport there was zero page overflow. Offline rendered unavailable metrics. All three focused Infrastructure browser tests passed with Chrome. The full browser suite had 5 passing and 11 failing tests. The older auth form tests render without the QueryClient provider required by their hooks. |
| USB Automation and streaming | The same canonical K20 ID exposed both Agent and USB presence. Chrome received actual H.264 stream frames and decoded them into a 496 × 1080 canvas. Recent and Home controls were exercised with 65 binary frames received by the end. K20 LAN was outside RFC1918 and raw ADB remained unprovisioned. |
| Install and lifecycle | K20 installed the pinned pure Python wheel in a release-local venv. Update, rollback, update and repeat install retained identity, credential, authorized keys and the host key. Release changed from `32f59b3e5e9cd9c2` to `525b0f770764233c`. Test install, update and uninstall in a temporary Termux tree passed with service calls stubbed. |
| Supervisor and recovery | Manual Agent down persisted across bootstrap. Agent crash changed PID 16883 to 16914. sshd crash changed PID 15902 to 16971 and SSH resumed. The launcher Restart SSH shortcut changed the SSH PID while the V2 listener was down and kept TesterLab PID 6041. The Server Status shortcut was tapped and the status script passed over SSH. Launcher accessibility inspection did not capture the transient status output. |
| Reboot and Wi-Fi | Reboot completed, Android reported `RUNNING_UNLOCKED`, and the Boot log recorded service-daemon startup at 14:54:35. Agent PID 5849 and sshd PID 5841 started without a manual Termux command. WSS returned under the same canonical ID. Wi-Fi was disabled for six seconds and restored to the same address without restarting the Agent. |
| Master outage | Stopped only the Agent TLS listener. Core and Web retained the node as offline, and local status/SSH continued. Listener restart recovered authenticated WSS and the same IDs. |
| Optional app and runtime | Android 14 arm64, SELinux Enforcing, Termux 0.118.3, Boot 0.8.1, Widget 0.15, Python 3.14.6, OpenSSH 10.5p1, runit 2.3.1-1. Agent RSS was approximately 32 MiB after boot. TesterLab stayed running through Agent and SSH tests and returned HTTP 200 after reboot. |
| Screen-off observation | Android was put in Dozing state at 14:55:47. All 31 observations from 14:56:16 to 15:26:16 had a fresh online snapshot and the same installation ID. USB remained attached for these samples. |
| Physical USB removal | PASS at 17:57 ICT. Owner unplugged USB and the Mac ADB list was empty. Strict key-only SSH succeeded over Wi-Fi on port 18022 with the original Ed25519 host key. Automation reported only `agent` on the same canonical node and Infrastructure reported online with a fresh snapshot. Agent and sshd retained PIDs 5849 and 5841. TesterLab returned HTTP 200. |
| Fresh Android | Blocked. Only the migrated K20 was available. Run the deployment guide on a separate clean compatible Android, verify the minimal package list, then test simultaneous distinct agents, boot, recovery, update and uninstall. |

The K20 initial deployment backup is `~/server/backups/install.zXXqgI`.
The Master dev backup was created before the additive migration in the
private PhoneServer application support directory. For rollback and credential
rotation, follow the [deployment guide](../../deploy/device-agent/termux/README.md).

## Corrective P1 review (after PR #3 merge)

Implementation branch `fix/device-agent-v2-p1` from merged V2
`1bb14ea`. The original K20 observations above remain historical evidence;
they do not certify this corrective change.

| Finding | Implementation and required verification |
|---|---|
| P1-01 | Add migration 0011, confirmed USB association, protected lookup, and canonical registry reconciliation. Verify Agent-first then authorized USB linking, conflict/replay rejection, stable ID/credential, restart and USB detach/reattach; preserve original K20 USB-first behavior. |
| P1-02 | Enforce current-session and telemetry freshness in Automation before sending commands. Verify fresh dispatch succeeds, stale/expired/future snapshots and offline sessions reject, no command is sent, pending commands are cleaned up. |
| P1-03 | Update all eleven legacy auth form tests to real QueryClient context and current API/store/navigation contracts. Static baseline comparison confirmed the three original test files are unchanged since pre-V2 `9f634a7`. Run the full browser suite on baseline and corrective branch to establish runtime results. |

Required before merging corrective PR: run online migrations and schema/Alembic
checks against the isolated test DB, all Core and Automation tests, OpenAPI check,
web lint/build and full browser suite, then focused K20/ADB smoke. Do not
interrupt the existing K20 or mutate dev data solely to validate the new
association; use disposable test identities and a controlled physical test
where feasible.

### DA-11 validation on 13 December 2026 ICT

Validated corrective head `4dedbc2` plus the sign-in label association fix.
The corrective branch originally passed 13 of 16 browser tests. Three
sign-in checks could not locate the input by label because hardcoded IDs
overrode FormControl's generated IDs. Removing those two attributes restored
the existing accessibility contract and all tests passed on rerun.

| Gate | Result |
|---|---|
| Isolated migration and schema | PASS. `phone_server_test` at `127.0.0.1:5433` advanced online from `20261213_0010` to `20261213_0011 (head)`. `alembic check` detected no pending operations and `app.scripts.verify_database_schema` passed. |
| Core and Automation | PASS. Full unittest discovery passed 5 Core and 8 Automation tests, covering binding conflicts, retry and credential preservation, registry restart and USB detach/reattach, stale/future/expired snapshots, offline commands, fresh dispatch correlation and timeout cleanup. |
| OpenAPI | PASS. `app.scripts.check_openapi --check-file` matched 69 paths and 107 schemas. The authenticated internal mapping route is excluded from public OpenAPI. |
| Baseline browser | Confirmed 11 failures and 2 passes at `9f634a7`, with the three auth form files failing for missing QueryClient context. The baseline checkout used the same installed dependencies and Chrome as the corrective run to control for runtime differences. |
| Corrective browser and build | PASS. Full Vitest browser suite passed 16 tests in 5 files using local headless Chrome. ESLint, `tsc -b` and `vite build` passed. |
| K20 physical | PASS against isolated corrective Master. Verified strict Wi-Fi SSH and unchanged host fingerprint, authorized USB and the original raw canonical ID. A disposable Agent on K20 enrolled over WSS and returned version 2.0.0. Linked the real USB identity to its Agent-first ID in the test DB. Automation restart loaded the mapping and returned the original Agent-first ID on USB, with fresh WSS and successful command dispatch. The physical cable remained attached during this test. |
| Existing K20 | The installed Agent remained online under its original ID and PID. sshd retained its PID and fingerprint, and TesterLab returned HTTP 200. No K20 service was uninstalled. The disposable processes and test enrollment were cleaned up. |

The dev database remains at `20261213_0010`. If the dev services
auto-reload into the corrective checkout before its schema is applied,
Automation defers USB discovery and reports an unavailable mapping. This was
observed during the checkout. The isolated smoke passed with `0011`.
Apply the approved schema migration before running the corrective Master
against dev. DA-06 live uninstall and DA-10 fresh-device gates remain
outside DA-11.

## DA-12 enhanced telemetry — validation gates

Owner-supplied K20 native shell evidence: /proc/meminfo provided MemTotal
5640832 kB and MemAvailable 3889312 kB; /proc/stat permission denied;
dumpsys battery could not find service. Locally approved Magisk su returned
UID 0 and both previously unavailable sources. Root battery sample:
77%, 25.7 C, 4079 mV, AC connected, status 4 (not_charging), health 2 (good).
These are pre-change observations, not post-change acceptance.

Static source audit: Agent RAM reads both native fields; Automation validates
the snapshot and Core forwards it; Infrastructure uses used/usable. No
definitive cause for missing live Infrastructure RAM established. Automation
formatter additionally required a normalized physical RAM tier; now measured
usable capacity is sufficient. Added RAM unavailable/restored diagnostics
and representative fixture tests. Do not claim a physical fix until checked.

Required local checks:
- Agent unittest discover -s tests (including K20 fixture, disabled/denied
  root, fixed commands, timeout/cooldown and native priority).
- Automation unittest discover -s tests (expanded WebSocket heartbeat, domain
  round-trip, ADB parity and older payloads).
- Core isolated test suite and generated OpenAPI export/check using the
  existing app.scripts.export_openapi and app.scripts.check_openapi; the
  checked-in generated artifact must be refreshed by that exporter before
  merge, not edited manually.
- Web build, lint, browser tests, health UI with valid, zero and missing data.
- On K20, update Master first, enable root telemetry locally and deploy the
  Agent release. Confirm Agent and SSH UIDs remain non-root, CPU after two
  samples, RAM used/available/usable, level, temperature, plugged vs status,
  new units and qualitative health. Check live data in authenticated API and
  both Web modules with USB disconnected. Check root disabled/denied behavior
  where safely possible and preserve SSH/TesterLab and identity.
- Confirm no remote root action, no new permission, no DB migration,
  no new listener, no SELinux change. Roll back Agent first if needed.

### DA-12 results on 13 December 2026 ICT

Reviewed branch checkpoint `95c98c5` from dev `fe797b7`. The older Agent
reported valid used and usable RAM when Wi-Fi was restored and remained
compatible with the updated Master. The previously missing RAM issue did
not reproduce. The pre-DA-12 Automation formatter did require an estimated
physical RAM tier. DA-12 uses the measured usable total.

| Finding | Severity | Correction and evidence |
| --- | --- | --- |
| DA12-F1 | P2 | Agent and USB CPU parsers could turn an impossible idle delta into 0% after counters changed. Invalid deltas now produce null. USB also drops its baseline after a failed read. The Agent fixture covers the impossible delta. |
| DA12-F2 | P2 | An explicitly invalid battery scale could be read as percent and malformed memory units could match a prefix. Both parsers now reject those inputs. A complete native battery sample with Android status unknown is kept without a privileged retry. |
| DA12-F3 | P1 validation | ES2020 TypeScript rejected `replaceAll` in the battery label. ESLint also rejected the existing Overview chart's mutable offset in the render callback. Replaced these with a regex replacement and cumulative counts, respectively. TypeScript, ESLint and Vite passed. |
| DA12-F4 | P1 release artifact | Generated OpenAPI was missing the new response schemas. Exported with the Core script and verified the checked-in artifact. |

| Automated gate | Result |
| --- | --- |
| Agent `python -m unittest discover -s tests` | 15 passed on Mac and on native Termux, exit 0. |
| Automation `python -m unittest discover -s tests` | 11 passed, exit 0, including legacy and expanded WebSocket payloads and ADB parity. |
| Core unittest discovery with `.env.test` | 6 passed, exit 0, on `phone_server_test` at 0011. Dev database remained at 0010. |
| `app.scripts.export_openapi` and `app.scripts.check_openapi --check-file` | Exit 0, 69 paths and 109 schemas. |
| Browser Vitest | 33 passed in 8 files, exit 0. Headless installed Chrome used a temporary Vite config with an isolated cache, React/React DOM deduplication, and prebundled Radix Select and AlertDialog. The initial run hit duplicate React hook contexts in the optimizer. |
| ESLint, TypeScript, Vite and formatting | ESLint exit 0 with one existing React Refresh warning. `tsc -b` and `vite build` exit 0. Prettier exit 0 for changed web files. Global Prettier still flags 34 files, all among the 36 flagged on dev. |
| Real Web | Infrastructure Overview and Nodes loaded. The K20 Health tab displayed expanded metrics at 390 px with zero page overflow. Automation Device Information displayed measured usable RAM and the same charging state on desktop. |

### K20 telemetry comparison

Live values vary between samples. The Agent heartbeat and both Master read
APIs agreed on the final battery fields. Reference reads used native
`/proc/meminfo` and fixed privileged `/proc/stat` and `dumpsys battery`.

| Metric | Android reference | Agent and Master REST | Live Web |
| --- | --- | --- | --- |
| RAM | MemTotal 5,640,832 kB, MemAvailable 3,820,540 kB | Usable 5,776,211,968 B, available 3,909,931,008 B, used 1,866,280,960 B | Infrastructure 5.4 / 3.6 / 1.7 GiB. Automation 1.7 of 5.4 GiB, 32%. |
| CPU | Two adjacent root counter windows implied about 2.7% and 5.6% | Sample 2.5%, max 2.8416 GHz | Automation 3% and 2.84 GHz on a nearby sample. |
| Level, temperature, voltage | 77%, 260 deci-°C, 4044 mV | 77%, 26 °C, 4044 mV | 77%, 26 °C, 4.044 V. |
| Status, power, health | status 3, all four power sources false, health 2 | Discharging, unplugged, good. Earlier plugged AC sample returned status not_charging and charging false. | Discharging in both views. Infrastructure shows Unplugged and Good. |
| Charge, limits, chemistry | 2,619,528 µAh, 0 µA, 0 µV, Li-poly | Same raw units and values | 2,619.5 mAh, 0 mA, 0 V, Li-poly. |

### Deployment and stability

After the owner restored the shared Wi-Fi, Core and Automation had loaded
DA-12, and the existing TLS ingress relayed the old Agent successfully.
Installed release `abfa55d8055ac475` over Wi-Fi with local root opt-in.
Previous release `525b0f770764233c` and private env backup
`~/server/backups/da12.N50zT1/agent.env` are available for rollback.
The installer and local comparison preserved credential state, identity,
authorized keys and SSH fingerprint. Canonical node
`device-184290df185e4f3fc4eb` remained unique.

With root fallback temporarily off, K20 remained online with measured native
RAM and null CPU usage and battery level. Re-enabled local fallback and
confirmed both fields returned. Agent and sshd ran as Termux UID 10484.
SELinux reported Enforcing. Root actions used fixed reads with three-second
timeouts and sixty-second failure cooldowns. Denial and command bounds were
tested without changing Magisk grants. Three process spot checks showed no
lingering `su`, `cat` or `dumpsys` collectors.

The owner shortened the observation to **60 seconds** and removed USB.
From 21:38:17 to 21:39:17 ICT, 13 API checks saw 7 distinct fresh snapshots,
one canonical node and agent-only presence. ADB was empty. No new disconnect
log entries were counted. Agent PID 31021, sshd PID 5841, TesterLab PID 5840
and the SSH fingerprint stayed stable. Key-only Wi-Fi SSH worked and TesterLab
returned HTTP 200. This is a one-minute observation with process spot
checks. Longer runtime and cumulative overhead were outside the revised gate.

The existing DA-11 USB discovery limitation on the dev schema at 0010
remains documented separately. DA-12 required no migration.

## DA-13–DA-15 acceptance (approved, not yet run)
Use [normative specification and gate matrix](da-13-15-unified-infrastructure.md). Owner supplies a second Android via USB; actual authorization, root, package and network state must be measured. DA-13: USB-only no-Agent Online even on different network, live ADB telemetry/stream, same canonical ID after enrollment, no stale/duplicate presence, permissions and streaming cleanup. DA-14: actual full CMS deploy on second phone, verified manual wait/continue, truthful logs, reload/reopen and recovery, native Termux services, SSH and Agent, unplugged Wi-Fi and reboot/unlock. DA-15: idempotent install, update, repair, rollback; uninstall only on explicitly authorized recoverable target, restore managed state. Test negative cases safely with fixtures; K20 and optional workloads untouched. Network-unreachable installation is not full acceptance. Record actual command/exit/count, release/identity, sanitized evidence, screenshots, DB/OpenAPI/browser results, blockers and rollback. No physical PASS from mocks. DA-06/DA-10 may be closed only when their actual outstanding gates are verified.

### DA-13 · 2026-12-14 · PARTIAL PASS
- 13.1–3. Automation reported one authorized Mi 8 Lite, Android 10, arm64,
  without Termux. CMS reported USB Online alongside one LAN K20.
  Discovered Android 10 diskstats System Size below /data capacity. Fixed
  estimator and reproduced nonzero usage (32%). Agent groups take priority,
  ADB fallback carries a sample time. USB expires at 12 seconds.
- 13.4–5. Chrome Nodes Health rendered 512 × 1080 canvas, Home control
  and launcher observed. No document overflow at 390 or 1440 px.
  [Desktop](evidence/d13-1440.png) · [Mobile](evidence/d13-390.png).
  Canvas masked for privacy. Multi-viewer physical cleanup still pending.
- 13.6. PostgreSQL test then backed-up dev through 0013. Core unittest 8,
  Automation 12 passed. K20 via current Agent LAN address, strict saved
  SSH host key, runit Agent 6112, sshd 6107 and TesterLab HTTP 200.
  No SSH config edit. Full cross-checkpoint checks below.

### DA-14 · 2026-12-14 · PARTIAL PASS
- 14.1–2. F-Droid index-v1, APK SHA-256 and apksigner verified for runtime
  1002, Boot 1000, Widget 1001. USB-only Android 10, arm64, 41 GiB free,
  SELinux enforcing, no su, no original Termux, TCP Master ingress reachable.
- 14.3–4. Assisted bootstrap uses local Termux UID, public script with digest
  check, host key attestation, SSH via selected USB. Native install requires
  interaction. No permission prompt automation.
- 14.5–7. PostgreSQL 0014, isolated test before dev. [CMS job](evidence/da14-job.png).
  First run exposed df indexing bug, corrected with regression test. CMS Retry
  revalidated, owner confirmed MIUI install prompt. Runtime installed hash
  verified. Android rejected remaining USB install. Observed persisted waiting
  gate and canceled predecessor. No enrollment ticket issued at this gate.
- 14.8. Full hardware verification remains open. DA-06/10 unchanged.

### DA-15 · 2026-12-14 · PARTIAL PASS
- 15.1–4. Disposable filesystem with real venv, pinned wheel, native target
  ABI and service fixtures, macOS atomic-rename adaptation. Repeat install
  preserves manifest. Removed one managed shortcut in the fixture, repaired,
  updated to a distinct temporary source release, rolled back, quarantined.
  Verified retained SSH, sentinel identity and app data. Exit 0.
- 15.5. Physical lifecycle requires verified enrollment first. Physical
  uninstall BLOCKED without separate explicit approval. Never run on K20.

### DA-13–15 verification record

2026-12-14 integration branch feat/da-13-15-unified-infrastructure, dev
ae9e9e6. DA-13 05ab31e, DA-14 51024b3, DA-15 383be3a, corrections 413b66d.
See the [roadmap](roadmap.md) for individual statuses.

| Validation | Result |
|---|---|
| Device Agent, Automation and Core, each using its venv and python -m unittest discover -s tests | Exit 0, 15, 19 and 13 tests respectively |
| Test dotenv with verified APP_ENV=test, phone_server_test on loopback 5433, make backend-migrate, alembic check, app.scripts.verify_database_schema, catalog sync | Exit 0 through 0014, no new upgrade operations. Development backup before additive upgrades. EDB untouched |
| python -m app.scripts.export_openapi and python -m app.scripts.check_openapi --check-file | Exit 0, 71 paths, 114 schemas |
| Producer and gateway npm run build including typecheck | Exit 0 each |
| Web tsc -b, eslint ., Prettier check changed sources, vite build | Exit 0, one existing Fast Refresh warning in Nodes route |
| Vitest run --browser.headless using temporary Vite config with installed Chrome channel, React dedupe and prebundled Radix Select and AlertDialog | Exit 0, 34 tests across 9 files including persisted gate and exact revision |
| Ruff check changed Python files, git diff --check, bash -n for Termux scripts | Exit 0 |
| PHONE_PROVISION_DIR pointing to pinned wheel cache, device-agent venv on PATH, python deploy/device-agent/termux/test-lifecycle.py | Exit 0, abfa55d8055ac475 → 13771655aae1d5f8 → original, then fixture-only quarantine |

Chrome, two viewers on one USB device. Two sockets opened, zero reconnects
during tab changes and polling. Collapse closed one socket and left the
other canvas at 512 × 1080. The second page closed before a second close
event was captured. Final idle reclamation was not independently measured.
[Live desktop](evidence/live15-1440.png) · [Live mobile](evidence/live15-390.png)
· [Persisted gate](evidence/da14-gate.png). No horizontal overflow detected.
Home action reached the launcher. No automated permission approval.

Mi 8 Lite stayed on the USB-first ID. Verified installed runtime and Widget
hashes on the device. The owner handled security prompts. Android reported
InstallFailed for Boot after Play Protect timeout. The remaining job stayed at
step 0 waiting_for_user version 6, including after CMS reopen and backend
reload. Native Termux launch and package installation were separately
exercised via authorized screen input, outside the blocked CMS step.
dpkg-query showed Python 3.14.10-3, OpenSSH 10.6p2-1, termux-api 0.60.1,
termux-services 0.13-1 and util-linux 2.42.4. No claim of Agent installation
or enrollment. No Debian, Node or application workloads provisioned.
The operator-controlled phone policy and APKs were left in place.
K20 strict pinned host access verified again at its current Agent-reported
LAN address, unchanged Agent and sshd PIDs and TesterLab HTTP 200.

## DA-13–15-FIX results

### FIX acceptance matrix

| FIX | Status | Evidence |
|---|---|---|
| FIX-01 Recovery/idempotency | PARTIAL PASS (code) | `native.py` RESUMABLE accepts fresh/partial/managed, rejects only foreign `~/server` or symlinked root; install.sh idempotent. Structured job `context` (migration 0015) stores fingerprint/last gate; resume no longer parses logs. Automated tests pass; physical resume from the incomplete Mi 8 Lite install NOT TESTED. |
| FIX-02 Repair/lifecycle | PARTIAL PASS (code) | `repair_via_bootstrap` repairs over bootstrap SSH 18023 when managed SSH 18022 is down; rollback.sh no-ops when already at previous release. Disposable lifecycle fixture exit 0. Physical repair/update/rollback/uninstall NOT TESTED. |
| FIX-03 Concurrency/enrollment | PASS (automated) | One live unclaimed ticket per target (duplicate issue -> 409, DB test), invite under `lock_identity`, active-job unique index retained, stale gate version/step checks retained. Core 18 tests exit 0 on isolated `phone_server_test` at 0015. |
| FIX-04 Field-level telemetry | PASS (automated) | `measurements()` fills only None fields from ADB, preserves zero, freshness-gates both sources. 4 new tests in `test_telemetry_merge.py` exit 0. Physical USB-only telemetry NOT TESTED (Master not running). |
| FIX-05 Deployment progress/logs | PARTIAL PASS | Modal already persisted via polling/reopen; added Cancelled icon, running/failed/waiting highlight, Retry for terminal failed/canceled jobs. Web `tsc`/`vite build`/ESLint/Prettier exit 0. Browser tests BLOCKED: no Chrome/Playwright in this environment. |
| FIX-06 Optional root telemetry | PASS (pre-existing, verified) | Agent `RootTelemetry` opt-in `AGENT_ROOT_TELEMETRY` (default false), persisted in `agent.env`; DA-12 K20 evidence stands. No SELinux/Magisk changes. |
| FIX-07 Protected device policy | PASS (code) | Serial/ID moved from `target.py` literals to Automation `PROTECTED_DEVICE_SERIALS`/`PROTECTED_DEVICE_IDS` settings (defaults preserve K20 protection). Existing K20 untouched this session. |
| FIX-08 Physical acceptance | BLOCKED / Waiting for User | Mi 8 Lite `1d361ca1` USB-connected, Android 10 arm64, Termux + Widget present, Boot missing, no root, 58%, 41 GiB free. Master not running; dev DB not at 0015. Needs operator: start Master after backup+migration, approve USB debugging, first-launch Termux/Boot/Widget, handle Play Protect for Boot, confirm gates. Do not bypass Play Protect. |

Automated results (this fix): Automation `python -m unittest discover -s tests` 22 passed; Device Agent 15 passed; Core (isolated test DB, dotenv `.env.test`) 18 passed; `alembic upgrade head` -> 0015, `verify_database_schema` passed; `check_openapi --check-file` 71 paths/114 schemas; lifecycle fixture `Disposable lifecycle OK`; `bash -n` and `git diff --check` exit 0. Ruff NOT RUN (not installed in venvs). Web browser suite NOT RUN/BLOCKED (no browser binary).

**Outstanding gates.** P1 release blocker is physical Termux:Boot acceptance.
Native bootstrap key comparison, runit startup, ticket consumption, USB/Agent
deduplication on this phone, Wi-Fi SSH after detach, reboot/unlock and
physical lifecycle have not been verified. Physical uninstall requires
separate owner approval. P2 follow-ups include multi-viewer idle observation,
broader role/device coverage, and recovery from partially written private
configuration. P3 existing Fast Refresh warning. No known P0 from this run.
Keep Draft. DA-06 and DA-10 remain open.

## DA-13–15-FIX2 results

### FIX2-01 artifact integrity — PASS (automated) / physical gate pending FIX2-08

| Check | Status | Evidence |
|---|---|---|
| Manifest pins match repository bytes | PASS | Regenerated `deploy/device-agent/termux/sources.json` with the reviewed procedure (`deploy/device-agent/termux/manifest.py`); diff contains exactly one line (rollback.sh `16803d04…` -> `4b43b3a3…`), all other 33 entries byte-identical. |
| Deterministic whole-manifest integrity test | PASS | New `backend-master/services/automation/tests/test_artifact_integrity.py::FullManifestIntegrity` hashes every manifest entry against actual bytes. Negative proof: with the stale rollback.sh pin restored, the test fails (errors=1); after regeneration it passes. |
| Real bundle() integration test | PASS | `BundlePath` tests exercise the real `artifacts.bundle()` code path over a hermetic fixture tree: correct archive members (`sources` + wheel, 0600 bytes), rejection of modified artifact, modified wheel, wrong release identity, and missing source. |
| Release identity change | PASS (documented) | New release digest = SHA-256 of the regenerated manifest: `4e47c2972abf91ff5178e238b531c59fc0edb9e50dab057b7412e68917f2f8b5` (old: digest of manifest pinning `16803d04…`). |
| Old persisted jobs | PASS (designed behavior) | Jobs persisted with the old `agent_jobs.release` value now fail the `release() != body.release` gate in the automation provisioning service and surface the "USB target or reviewed release changed. Cancel and review" gate. No silent retargeting; operator cancels and re-deploys. |
| Physical acceptance | NOT TESTED | Depends on FIX2-08 physical round (real bundle deployment to the disposable device). |

No weakening of checksum/signer/TLS/SSH verification; pins are generated only by the reviewed manifest script at authoring time, never at deployment.

Automated command: `backend-master/services/automation/.venv/bin/python -m unittest discover -s tests` -> **29 tests, OK** (22 pre-existing + 7 new FIX2-01). Commit SHA recorded in PR #7 handoff.

### FIX2 physical preflight — 2026-12-21

- Dedicated Postgres.app cluster ready on 127.0.0.1:5433. Dev was at
  20261214_0014 with no other database sessions at preflight. Verified both
  Core DB URLs target phone_server_dev. Created a private logical backup
  with `make db-backup`, then decoded it with `pg_restore -f /dev/null`
  (exit 0). `make backend-migrate` applied 20261214_0015 successfully,
  schema verification, catalog sync and seed passed.
- Core /ready and web returned HTTP 200. Started Automation, Gateway and
  Producer with `make automation-run`; Automation /health returned ok,
  gateway listened on 8301 and producer reported local IPC ready.
- Automation regression suite: 29 tests, OK.
- Physical acceptance remains BLOCKED: repeated `adb devices -l` showed
  an empty device list, Automation reported zero authorized and unauthorized
  devices, and the USB I/O registry showed controllers only. Need the
  operator to restore USB data connectivity and confirm Android debugging.

- USB recovered on subsequent operator reconnect: ADB authorized Mi 8 Lite
  serial `1d361ca1`, Android 10, battery 82%; Termux and Widget installed,
  Boot absent. Automation health reported one authorized device. Phone
  reached Master over Wi-Fi (one ICMP response); TLS ingress started at the
  existing certificate-matching address and a CA-verified HTTPS request
  reached FastAPI (404 for the undefined /health endpoint).
- `verify_apks()` passed all three cached APK hashes and signers; real
  `bundle(release())` produced 245760 bytes at reviewed release
  `4e47c2972abf91ff5178e238b531c59fc0edb9e50dab057b7412e68917f2f8b5`.
- Existing active install job is waiting at runtime on prior release
  `927d45c564be…`. Operator must cancel it via authenticated CMS and start
  a new job against the reviewed release. Physical enrollment and lifecycle
  remain pending.

- Operator canceled the stale install and started a new job using
  `4e47c2972abf…`. ADB showed PlayProtectDialogsActivity while phase 0
  was running. Operator reported Play Protect declined installation.
  Confirmed Boot still absent; the new job persisted `waiting_for_user`,
  step 0, version 2, message "USB install declined. Review the Android
  install prompt and retry". The explicit Android gate is PASS. Physical
  provisioning, enrollment, recovery, and lifecycle acceptance remain
  BLOCKED on Android package approval. Do not bypass Play Protect or
  substitute a different package. Resume this same job after a permitted
  verified installation.

- Owner subsequently reported manually disabling Play Protect on the
  unrooted Mi 8 Lite and installing Termux:Boot. ADB confirmed
  `com.termux.boot` present, installed base APK SHA-256
  `6f7cf9b94f539d3efd4af3544ff819947b49395275d8cfa7e5f80de14f3d9cf8`
  matches the reviewed pin. Termux and Widget had been launched;
  Boot still showed `notLaunched=true`. Owner should re-enable Play Protect,
  open Boot once, and continue the existing job. Physical enrollment pending.
  Play Protect setting was reported by owner, not independently measured.

### FIX2 physical installation and live Repair — 2026-12-21

| Check | Status | Evidence |
|---|---|---|
| Native bootstrap | PASS (recovered) | All three APKs verified and first-launched. Copied script SHA-256 matched CMS. Existing-profile guard found only a zero-byte regular stock `~/.ssh/authorized_keys`, no managed root/service or active SSH. Preserved it as `~/.ssh/authorized_keys.pre-phone-setup`; the reviewed bootstrap ran with native UID 10224. Python 3.14/OpenSSH 10.6 packages already present. |
| SSH host authentication | PASS | Termux-displayed ED25519 fingerprint matched independent ADB-forwarded scan. Stock sshd was disabled, package-owned and a regular service file. Verified key-only login and native prerequisites. Fixed stdout banner parsing, strict known-hosts path quoting and capitalization of OpenSSH effective policy. No change to trust requirements. |
| CMS deployment | PASS (recovered) | Same job on reviewed release `4e47c2972abf…` completed step 3, version 23, groups skipped/completed/skipped/completed. Installer started Agent and enrolled on existing canonical ID `device-19aa23ba9b4eda61a6e9`; adopted runsv retained its down state, so explicitly brought up verified managed sshd through still-pinned bootstrap recovery. The final verification initially rejected capitalized OpenSSH policy; corrected exact case-insensitive match. Retried via authenticated CMS to completed, then stopped only the bootstrap SSH PID after verified USB and LAN SSH. |
| Fresh stock SSH adoption regression | PASS (fixture) | Installer now runs `sv -w 8 up sshd` only after explicitly authorized stock adoption. Disposable lifecycle fixture verifies backup down marker, one explicit up, repeat install, distinct update, rollback, quarantine and retained data. Regenerated only install.sh manifest pin; new bundle release `5721e9a5af063e81c43986059620a373fe472c12e6a0e7754242d7793e61961c`, actual bundle 245760 bytes. Fresh end-to-end install of this amended script remains untested. |
| Live Repair | PASS (healthy/no-op) | Authenticated CMS Repair using new manifest completed step 3, version 8, skipped/skipped/skipped/completed. Managed state verified and key-only recovery retained. Controlled missing-artifact repair not yet tested. |
| SSH over Wi-Fi | PASS | Strict host verification via 192.154.19.100:18022 (UID 10224); sshd and device-agent both running. USB-free 60-second observation four samples at 21:43:54, 21:44:14, 21:44:34, 21:44:54 ICT, all USB absent, Agent running and SSH listening. Actual SSH login after physical unplug succeeded. |
| Live telemetry | PARTIAL PASS | Master reported current Agent health, supervisor/boot and both enabled services; native RAM used 2575904768 bytes, usable total 6002757632 bytes. Battery fields from native Agent unavailable on unrooted phone. |
| Regression | PASS | Automation unittest 32/32 (including manifest and SSH regressions); Agent unittest 15/15 from device-agent working directory; `bash -n deploy/device-agent/termux/install.sh`; disposable lifecycle `PHONE_PROVISION_DIR=... python3 deploy/device-agent/termux/test-lifecycle.py` OK; `git diff --check` PASS. |

Boot artifacts verified; physical reboot/unlock and distinct live update,
rollback and uninstall remain unverified. Keep PR draft until remaining
mandatory gates are addressed. No physical uninstall authorization.

### FIX2 reboot and controlled live Repair — 2026-12-21

- Owner explicitly authorized reboot and repair on Mi 8 Lite serial
  `1d361ca1`. Before reboot, verified USB, pinned LAN SSH, Boot script and
  recovery shortcut; ADB uptime 115637.59 seconds. First reboot completed
  (uptime 26.22 seconds and user unlocked), but no Termux services came up.
  MIUI Autostart UI initially allowed only an unrelated app. Owner enabled
  Termux, Termux:Boot and Termux:Widget locally; verified all three switches
  on-screen. Second reboot completed (25.92 seconds uptime), then at 86.81
  seconds runit and both services were present without launching Termux
  manually. Strictly pinned LAN SSH and authenticated Agent telemetry
  resumed on the same canonical ID; new sshd PID 7523, Agent PID 7525.
- Controlled missing-artifact Repair: verified managed
  `~/bin/server-status` in install manifest, checked pinned SHA-256,
  moved it to private `~/server/backups/fix2-server-status` with no
  overwrite, then started Repair in authenticated CMS. Real installer
  re-created exact executable bytes (both hashes matched), services
  retained both PIDs. Initial verify waited for fresh connection due to
  intermittent Wi-Fi TCP timeout. ADB SSH and ICMP were available and
  both services were running; native Termux TLS TCP probe timed out.
  Android netpolicy showed UID idle/standby transitions. Opening Termux
  restored CA-verified TLSv1.3 and Agent telemetry. Owner reported setting
  per-app MIUI Battery saver to No restrictions. Job resumed at verify
  and completed step 3/version 10, skipped/skipped/completed/completed.
- Boot/unlock and actual repair of missing owned file PASS with operator
  settings and recovered connectivity. Sustained background verification
  after the battery setting change is recorded separately.

- Isolated Core database `phone_server_test` at 127.0.0.1:5433:
  schema verification PASS, 18 unittest checks OK (connectivity-failure
  fixture emitted its expected diagnostic), OpenAPI check PASS
  (71 paths and 114 schemas).

- Background verification PASS after owner-reported per-app battery setting:
  120 seconds, seven samples between 21:55:44 and 21:57:44 ICT at 20-second
  intervals. Every sample had fresh increasing checked_at, Agent running,
  SSH listening. At 21:58:02, pinned LAN SSH succeeded with screen
  `mWakefulness=Asleep`; sshd PID 7523 and Agent PID 7525 unchanged;
  restored helper hash matched the reviewed pin. Durable install and both
  Repair jobs remained completed. Longer unplugged screen-off soak,
  distinct-release update, physical rollback and physical uninstall are
  still unverified. K20 was not targeted during this run.
