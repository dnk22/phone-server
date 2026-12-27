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
