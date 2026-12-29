---
name: phone-server-device-agent
description: Develop, provision or verify native Termux Device Agent V2, identity, enrollment/WSS, health, SSH/runit, boot/recovery and fixed lifecycle operations.
---
# Agent workflow

- Follow harness and graph agent route. Read V2 architecture/contracts, DA-13–15 delta when provisioning, and Termux guide before touching a device. Inspect current code, platform ABI and actual target preflight.
- Preserve one native headless Python process, stable identity/credentials, authenticated ready/reconnect, independent offline collectors, explicit unknown/stale state, bounded logs and allowlisted fixed commands. No required Debian/Node/root or inbound Agent API.
- Keep runit as OS supervisor for device-agent/sshd, independent SSH/status and boot recovery. Respect intentional down states. Android boot/unlock/force-stop restrictions require observed verification, not assumed recovery.
- Installer owns only managed files. Preserve identity, host keys/operator keys, private state and existing workloads. Verify APK/plugin signatures, ABI, pinned release/wheel hashes, target and recovery path. Confirm manual Android gates by server recheck; never bypass permissions or expose secrets. Use approved scoped USB/SSH profile only.
- Test fixtures and native hardware separately; protect K20, use distinct disposable target for uninstall/fresh install and verify alternate access before interrupting SSH. Record missed physical gates via H-04/H-05 and V2 acceptance when applicable.

## Platform checks

Use infrastructure for host and supervisor decisions and security for credentials/enrollment changes. Distinguish intentional stop, OS process death, transport loss and expired/revoked enrollment; no automatic destructive repair or broad command fallback. Evaluate actual Android version/OEM background and boot behavior, ABI, battery/thermal/storage headroom. Keep native operations bounded and logs redacted; real boot/force-stop/reconnect behavior requires approved device evidence, not emulator/source inference.

For CE work, route via the approved connectivity contract. Preserve identity and legacy origin until authenticated trust migration; discovery is an untrusted hint, not registration or credential authorization. Do not import extension code into Agent Core.
