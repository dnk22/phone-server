---
name: phone-server-device-agent
description: Refactor, deploy or debug Device Agent V2 on Android Termux, including identity, enrollment, WebSocket, health, runit, SSH, boot, logging and recovery.
---
# Agent workflow
Read docs/device-agent-v2/{architecture,contracts,roadmap,acceptance}.md. Inspect existing Agent modules and actual target preflight.
- Headless native Termux Python, one process, minimal dependencies. Check Android/Bionic compatibility (including native Python wheels), avoid mandatory Debian/Node/root. No Web UI or inbound HTTP server.
- Persistent random Agent installation ID, separate canonical device ID and corroborated physical ID. Per-Agent credentials, same-origin WS resolution, bounded handshake/timeouts, authenticated ready before online, heartbeat and backoff+jitter. Validate session/message identity, reject stale sessions, never send secrets to untrusted origin.
- Health/network collectors run independently of WS; use cache and offload blocking OS reads; distinguish unavailable from stopped/zero. Reuse correct collectors. Core service state and logs bounded, redact secrets.
- runit supervises only device-agent/sshd by default; Agent calls allowlisted fixed argv management actions. No custom watchdog, arbitrary remote shell, app installation or implicit root. Preserve independent optional app services.
- Installer under deploy/device-agent/termux owns only its artifacts. Audit package/plugin versions, signing, permissions, paths and existing SSH before install. Repeat install/update preserves identity, host keys and app data. Backup/rollback; no duplicate processes, destructive init or SELinux changes.
- Test actual K20 via authorized local SSH/USB, not simulated success: key-only Wi-Fi unplugged, recovery shortcut, controlled crash and reboot/unlock, Master outage/reconnect, update/idempotence. Verify alternate access before interrupting SSH. Fresh device is distinct acceptance; no proof if inaccessible. Document boot/Android restrictions and exact commands.

## DA-14/15 provisioning
Follow DA-13–15 specification. Master may orchestrate the existing Termux installer via authorized USB assisted setup, verified optional root provisioning or trusted existing SSH, not arbitrary shell exposed to users. Verify APK/source/signature/ABI and pinned wheel/release hashes; do not replace incompatible apps or bypass local prompts. Use actual Termux UID, private config/ticket delivery and short-lived enrollment near consumption. No root requirement, no visible/shared-storage secrets. Manual gates pause until explicit confirmation and observed verification. Check existing install, preserve keys/identity/apps, verify target every phase; safe retry/rollback/cancel. New USB phone for fresh install; K20 protected. Never report installed awaiting connectivity as verified enrollment. Uninstall only with explicit destructive authorization and recovery; preserve user data/SSH and restore managed state when testing.
