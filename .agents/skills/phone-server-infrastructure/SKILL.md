---
name: phone-server-infrastructure
description: Plan, provision, operate or verify native host deployment, Termux/macOS/Linux services, runit, networking, Cloudflare ingress, observability, resource budgets, backup and recovery.
---
# Infrastructure workflow

Use the infrastructure graph route and project architecture. Agent-specific boot/installer rules belong to the device-agent skill; database lifecycle and migration to postgresql; trust boundaries to security.

## Host and lifecycle

- Preflight the approved host and profile: platform/ABI, runtime versions, available RAM/disk/thermal headroom, DNS, bind addresses/ports, storage/permissions, supervisor, existing workloads, credentials and alternate recovery access. Check manifests and actual process state; desktop assumptions do not prove native Android compatibility.
- Keep a single OS supervisor per process. Respect explicit stopped/disabled state, restart limits, safe shutdown, dependency order and bounded logs. A running PID is liveness, not readiness; readiness checks the prerequisites needed to serve the advertised capability. Distinguish missing, starting, unhealthy and stopped. Avoid restart storms and broad process kills.
- Configure only selected services and documented dependencies; distinguish loopback, private LAN and public ingress. Verify bind conflicts and actual reachability. Cloudflare outbound tunnel may provide browser-to-Master ingress but cannot prove device media reachability. Never expose internal APIs, raw ADB, SSH, DB or local producer IPC; use security route for ingress/credentials. No new transport selection without approved design.
- Stage reproducible updates from verified artifacts/lockfiles; keep configuration and persistent state out of disposable release paths. Plan reversible cutover, compatible schema and a verified backup/restore before destructive steps. Use OS-specific native deployment supported by the project; don't introduce Docker/Kubernetes/systemd on Termux by default.
- Observe resource headroom, errors, request/operation latency, queue saturation, process restart count and log growth; correlate through redacted request/job/session IDs, never secrets. Confirm Android background execution, reboot, unlock and recovery on the real approved target. Runit cannot guarantee Android keeps its parent app alive.

## Acceptance

For the affected profile check preflight, isolated start/readiness, missing optional service, stop/restart, data preservation, network exposure and rollback/recovery. Run real platform/network checks only with explicit scope and target authorization; log their results separately from builds and mocks. Never interrupt unrelated hosts or the protected phone to simulate failure.

For CE work, independent extension setup is a reviewed deployment unit; use actual platform readiness and assisted consent, never a generic package runner. Removing an active route requires verified alternate recovery.
