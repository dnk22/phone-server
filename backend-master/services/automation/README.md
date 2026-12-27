# Automation Device And Stream Architecture

Automation owns a memory-only live device registry; losing the final valid
presence source removes the device from that registry. Core's unified
Infrastructure inventory independently retains enrolled offline nodes (DA-13).
See [project architecture](../../../docs/project/architecture.md) for current
versus target service boundaries; Stream remains bundled with Automation today.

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

## Streaming

All scrcpy ownership is on the Master in v1. Python and the Device Agent never
relay video.

USB:

```text
FE <-> Gateway <-> Master producer <-> scrcpy <-> USB ADB <-> Android
```

LAN:

```text
Device Agent -> authenticated WS -> Master presence
Master producer -> scrcpy -> ADB TCP/IP over private LAN -> Android
FE <-> Gateway <-> Master producer
```

ADB TCP/IP must already be provisioned, for example by an initial USB setup or
Android Wireless Debugging. Set `ADB_TCPIP_READY=true` only after that setup.
The Master validates and probes the reported private endpoint before selecting
it. Raw public ADB endpoints are rejected.

WAN:

```text
Device Agent -> outbound authenticated WSS -> Master presence
Master producer -> future secure reachable ADB transport -> Android
```

WAN presence works now. WAN streaming intentionally returns
`REMOTE_ADB_TRANSPORT_UNAVAILABLE` until a secure overlay/tunnel resolver is
implemented. No tunnel vendor and no public ADB exposure are included here.

The stream Gateway only owns session reservation, scoped ingest/viewer auth,
binary relay, control relay, viewer count, backpressure, idle timeout, and
cleanup. The producer owns per-device scrcpy sessions and exposes only a local
Unix socket to Automation. Shared wire messages remain in
`shared/contracts/screen-stream` at protocol version 1.

## Processes

Master:

- Core FastAPI
- Automation FastAPI
- `screen-stream-gateway`
- `screen-stream-producer`

Worker:

- Python `device-agent`

From the repository root:

```sh
make automation-install
make automation-run
```

Automation defaults to `8300`, Gateway to `8301`, and producer IPC to
`/tmp/phone-server-screen-stream-producer.sock`.

`SCREEN_STREAM_PRODUCER_ADAPTER=scrcpy` is the default. Install scrcpy 3.3.4 on
the Master before starting Automation; Homebrew locations are detected
automatically. Set `SCRCPY_SERVER_PATH` and `SCRCPY_SERVER_VERSION` when using a
different installation layout or server build. For protocol plumbing without a
device, run `make automation-run SCREEN_STREAM_PRODUCER_ADAPTER=mock`.

The producer connects to the local ADB server, pushes the installed scrcpy
server to the selected device, and relays framed H.264 packets to the Gateway.
Browser viewers decode H.264 with WebCodecs. A new viewer requests a fresh
keyframe so it can join an already-running stream without missing codec setup.
When the last viewer disconnects, the Gateway keeps the producer alive for
`SCREEN_STREAM_IDLE_TIMEOUT_SECONDS` (10 seconds by default). Acquiring the
same device during that window reuses the active session; otherwise the
Gateway stops the producer when the idle timeout expires.

Core exposes `/api/v1/automation/devices` and FE-facing stream lifecycle
routes. ADB commands, internal Agent relay, producer IPC, Gateway internal REST, and ingest
WS remain internal. `auto.device.view` controls viewing; `auto.device.control`
is scoped into viewer sessions and enforced by the Gateway.

Realtime media volume, brightness, and power controls use the same viewer
WebSocket and are applied by the Master producer. Volume targets Android's
media stream. Changing brightness switches Android from automatic to manual
brightness before applying the requested level; producer state responses are
the authoritative values shown by viewers.

Primary Master platforms are macOS and Linux. Android as Master is best-effort.
