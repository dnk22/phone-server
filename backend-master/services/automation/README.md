# Automation Device And Stream Architecture

Automation owns a memory-only live device registry. There is no persistent
offline inventory: losing the final valid presence source removes the device
from the registry and from the FE response.

## Presence

USB presence does not require a Device Agent:

```text
Android -> USB ADB -> Master ADB discovery -> Automation live registry
```

LAN and WAN presence require the Python Device Agent:

```text
Device Agent -> HTTP bootstrap -> authenticated persistent WS
             -> hello/ready -> heartbeat -> Automation live registry
```

HTTP bootstrap alone is not connected state. The device becomes live only
after session authentication and the `hello`/`ready` handshake. Agent
disconnect or heartbeat expiry removes only Agent presence. USB removal removes
only USB presence. A device is deleted when neither source remains.

The physical identity key is hashed into a deterministic public `device_id` and
merges USB and Agent presence without exposing the raw identifier. Configure
`DEVICE_PHYSICAL_ID` to the Android `ro.serialno` value when the Agent cannot
read it itself. IP addresses are never used as physical identity.

## Device health

The live registry keeps only the latest normalized battery, CPU, memory,
storage, and uptime snapshot. USB devices are sampled by the Master through
ADB; Agent devices attach their cached snapshot to the existing authenticated
heartbeat. Health is returned by the existing device list/detail REST APIs and
is never persisted.

Fast USB metrics use `ADB_HEALTH_REFRESH_SECONDS` (10 seconds by default).
Primary `/data` storage uses `ADB_STORAGE_HEALTH_REFRESH_SECONDS` (60 seconds
by default). CPU usage is calculated from consecutive `/proc/stat` samples, so
the first sample is null. CPU temperature is reported only when thermal sysfs
provides an explicitly CPU-labelled sensor; unsupported devices return null.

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
make worker-install
make worker-run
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

Core exposes only `/api/v1/automation/devices` and FE-facing stream lifecycle
routes. ADB commands, Worker WS, producer IPC, Gateway internal REST, and ingest
WS remain internal. `auto.device.view` controls viewing; `auto.device.control`
is scoped into viewer sessions and enforced by the Gateway.

Primary Master platforms are macOS and Linux. Android as Master is best-effort.
