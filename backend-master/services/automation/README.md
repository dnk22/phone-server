# Automation Service — live inventory and fixed device operations

Automation owns a memory-only live device registry; losing the final valid
presence source removes the device from that registry. Core's unified
Infrastructure inventory independently retains enrolled offline nodes (DA-13).
See [project architecture](../../../docs/project/architecture.md) for current
service boundaries. [Stream Service](../stream/README.md) owns screen sessions, viewer credentials, media relay and control.

## Presence

USB presence does not require a Device Agent:

```text
Android -> USB ADB -> Master ADB discovery -> Automation live registry
```

The Agent enrolls through Core and connects outbound over WSS. Core
authenticates each connection and forwards it to loopback-only Automation.
Automation publishes presence after ready and expires it after 30 seconds
without a heartbeat. PostgreSQL retains the enrolled node and last-seen time
through Core. Automation retains only live device sources.

Issue the invitation with the canonical ID of a currently connected USB
device to merge USB and Agent presence. Names and claimed network addresses
have no effect on device identity. Agent-only enrollment receives a Master ID.
See the [deployment guide](../../../deploy/device-agent/termux/README.md).

## Device health

The live registry keeps only the latest normalized battery, CPU, memory,
storage, and uptime snapshot. USB devices are sampled by the Master through
ADB; Agent devices attach their cached snapshot to the existing authenticated
heartbeat. Health is returned by the existing device list/detail REST APIs and
is never persisted.

Fast USB metrics use `ADB_HEALTH_REFRESH_SECONDS` (10 seconds by default).
Storage uses `ADB_STORAGE_HEALTH_REFRESH_SECONDS` (60 seconds by default). CPU
usage is calculated from consecutive aggregate `/proc/stat` samples, so the
first sample is null. Maximum CPU frequency is read once from cpufreq and cached.

RAM `usable_total_bytes` and `used_bytes` come from `MemTotal` and
`MemTotal - MemAvailable`. Physical RAM is a conservative normalization of
`MemTotal` to a standard hardware tier because Android does not expose reserved
RAM in `/proc/meminfo`.

Storage prefers `dumpsys diskstats`: `System Size` is the physical device tier,
while `Data-Free` supplies `/data` usable and free capacity. Device-level used
storage is physical capacity minus `/data` free space, accounting for capacity
reserved outside `/data`. If diskstats is unavailable, `/data` plus conservative
hardware-tier normalization is used as a fallback.

## Independent lifecycle

```sh
make automation-install
make automation-run
make automation-build
```

Automation is Python-only, loopback port 8300. It owns live discovery, Agent
presence, health, provisioning and fixed screenshot/reboot actions. It does not
start or query Gateway, Producer or the Stream API. The narrow authenticated
`POST /internal/v1/stream-targets/{device_id}` resolves a canonical device ID
through the same reachability checks as fixed device actions; it never accepts
an ADB target from the caller. Use a shared private `STREAM_SERVICE_TOKEN` with
Core and Stream (distinct from Agent and Gateway credentials). Core composes
transport eligibility and Stream readiness for UI; Automation's availability
does not depend on Stream.

### CE-02 — assisted LAN and USB recovery

Optional deployment config (off by default):
- `PHONE_MASTER_PROFILE_PATH`: operator-reviewed absolute path to public
  Master profile JSON from Core; trusted fresh USB install bundles it over
  existing verified SSH with existing CA. No Master private key on phone.
- `PHONE_DISCOVERY_ENABLED=true` and `PHONE_DISCOVERY_INTERFACE=wlan0`:
  configure fresh Agent opt-in; prepare both reviewed optional wheels first.
  For existing Agent, change its private configuration through approved
  recovery/update; never overwrite trust or existing config.
- `PHONE_USB_REVERSE_DEVICE_IDS`: comma-separated exact authorized enrolled
  canonical IDs. Empty disables reverse. Mapping is fixed device TCP 18443 ->
  local ADB host TCP 8443; requires co-located real TLS ingress, known verified
  USB SSH key and matching installed identity. Agent must separately have
  `MASTER_USB_REVERSE_ENABLED=true`. Reconciler uses current physical USB
  transport ID, never adopts a foreign mapping, cleans only its own exact
  mapping and refuses if Android cannot prove loopback listener scope using
  `ss -ltn`. Unknown mapping after crash/reconnect needs manual review. Do not
  enable on protected devices; confirm actual listener scope and recovery on
  an explicitly authorized disposable device.
- `PHONE_LAN_INTERFACE`: authorized Master-side LAN interface (e.g. en0).
  `PHONE_LAN_DEVICE_IDS`: explicit allowed canonical device IDs. With reviewed
  optional ifaddr package installed, CE-02 scoped paths compare the Core-observed
  authenticated socket peer to the current reported private LAN address on
  that interface and verify SSH via the previously pinned per-device ED25519
  key, fixed port 18022. SSH unavailable/mismatch never rewrites the key.
  CE-05 network ADB needs current verified SSH and a persisted Core-confirmed USB association, then actual authorized ADB and canonical identity check. Android Wireless debugging TLS is preferred; existing approved 5555 is LAN-only. Legacy CE-01 telemetry-only LAN endpoints no longer authorize ADB. Agent presence is not SSH/ADB proof.

Core-observed peer, route source and SSH readiness are optional metadata in
node snapshots; existing UI/wire schema remains compatible. Disabling optional
switches retains the original configured route, native SSH/provisioning, USB
only inventory/stream and trust. Real physical recovery remains owner tested.

### CE-03 — independent extension executor

The authenticated loopback internal route `POST /internal/nodes/extensions/execute` is dispatched
only to an explicit adapter registration in `app/integrations/device_agents/extensions.py`.
It verifies reviewed manifest and artifact hashes, fixed operation/config allowlists, canonical
Agent or authorized physical USB binding and protected target policy. Adapters must independently
validate platform/dependencies/config, use bounded reviewed operations, and produce fresh
observations and verified independent-recovery/rollback proof. No arbitrary command dispatch.
The USB provisioning lock is shared across extension operations; a private attempt receipt
prevents blind replay of a duplicate job/operation after an unknown result. Keep receipts with
the deployment cache for reconciliation. Core independently verifies the desired state.
No native Agent service or provider package is installed by this phase.

### CE-04 — Tailscale private overlay

See [assisted extension deploy guide](../../../deploy/extensions/tailscale/README.md).
Provider membership uses the optional native Master CLI and private per-device
policy, verified against the actual authenticated peer on the direct TLS
Agent ingress. A verified overlay only enables management observation; SSH
readiness requires strict existing host-key and operator-key proof, and CE-05 ADB requires a separate explicit opt-in, TLS pairing and real verification. The Android adapter is assisted;
no provider login, install command or APK is shipped. Provider outage is
unavailable, not an inventory removal or a fabricated installed state.


### CE-05 — verified Stream setup

See [Stream extension guide](../../../deploy/extensions/stream/README.md). The
Automation resolver alone selects USB, verified LAN or scoped Tailscale ADB.
It reads only the fixed TLS port property from a pinned SSH host, verifies
actual ADB authorization and hashes the returned physical ID against the
persisted USB association. No network address from Web or telemetry alone
is accepted. The Master opt-in is `PHONE_STREAM_OVERLAY_DEVICE_IDS`; LAN uses
the existing CE-02 interface/device allowlist. Background checks are limited
to associated, explicitly allowed live targets (four concurrent checks);
readiness proof expires after 30 seconds and is invalidated on route or USB
association changes. No capture is started by these checks. Upgrade the
Automation and Stream private contracts together; Core public contract stays
compatible. USB-only viewing is independent of setup or enrollment.
