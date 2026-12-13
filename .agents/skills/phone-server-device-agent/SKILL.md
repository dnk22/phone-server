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
