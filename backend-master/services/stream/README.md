# Stream Service — approved service boundary

Owner scope: independent Master Stream service, with CE-05 verified USB/LAN/private Tailscale ADB and a setup-only extension. No on-device Producer, permission model, database or UI redesign.

## Decision

Moving only the two Node packages would leave session ownership and lifecycle in Automation. Duplicating device discovery/identity in Stream would break canonical USB/Agent reconciliation. Instead move the existing Python session coordinator, Gateway and Producer as one optional deployment unit. Core retains user RBAC and public API compatibility; Automation remains the authority for live device identity and the verified private ADB target. Stream uses a narrow authenticated loopback request to resolve a target on new capture; existing sessions are managed without Automation. Core reads Stream readiness/state separately from inventory. Missing Stream must not prevent device management. Screenshot/reboot remain fixed device actions in Automation; interactive scrcpy control remains Stream.

Co-location on the Master remains required for current ADB and Unix socket. Private overlay ADB is supported conditionally; real device and WAN acceptance are separate. Session state is transient; stop the old Automation bundle before upgrading and restart the entire Stream unit together. Rollback restores previous bundle after stopping Stream; no schema changes.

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

ADB must be owner-authorized through the verified CE-02 LAN route and confirmed USB association. Android 11+ Wireless debugging TLS is preferred; existing approved 5555 is LAN-only. The pinned SSH host supplies the current TLS port, and ADB must return the correct physical identity. Telemetry alone never authorizes a network endpoint.

WAN:

```text
Device Agent -> outbound authenticated WSS -> Master presence
Master producer -> Android Wireless debugging TLS via verified Tailscale -> Android
```

WAN presence alone never implies streaming. Private WAN requires current verified CE-04 Tailscale membership, a separate Master opt-in, pinned SSH and actual authorized Wireless debugging TLS ADB. Legacy 5555 and Cloudflare/public ingress are not WAN ADB routes. See [assisted Stream extension](../../../deploy/extensions/stream/README.md). Unverified routes fail closed; network readiness expires after 30 seconds or immediately on observed route/association changes. The existing capture is not migrated; close/reacquire after cleanup.

The stream Gateway only owns session reservation, scoped ingest/viewer auth,
binary relay, control relay, viewer count, backpressure, idle timeout, and
cleanup. The producer owns per-device scrcpy sessions and exposes only a local
Unix socket to the Stream API. Shared wire messages remain in
`shared/contracts/screen-stream` at protocol version 1.

## Processes

Master:

- Core FastAPI
- Automation FastAPI for live device targets (separate lifecycle)
- Stream API (Python, session coordinator)
- Gateway (Node)
- Producer (Node)

Worker:

- Python `device-agent`

From the repository root:

```sh
make stream-install STREAM_BOOTSTRAP_PYTHON=python3.12 # choose installed Python >=3.11
make stream-run
make stream-build
```

Stream API defaults to loopback `8302`, Gateway to `8301`, and producer IPC to
`/tmp/phone-server-screen-stream-producer.sock`.

`SCREEN_STREAM_PRODUCER_ADAPTER=scrcpy` is the default. Install scrcpy 3.3.4 on
the Master before starting Stream; Homebrew locations are detected
automatically. Set `SCRCPY_SERVER_PATH` and `SCRCPY_SERVER_VERSION` when using a
different installation layout or server build. For protocol plumbing without a
device, run `make stream-run SCREEN_STREAM_PRODUCER_ADAPTER=mock`.

The producer connects to the local ADB server, pushes the installed scrcpy
server to the selected device, and relays framed H.264 packets to the Gateway.
Browser viewers decode H.264 with WebCodecs. A new viewer requests a fresh
keyframe so it can join an already-running stream without missing codec setup.
When the last viewer disconnects, the Gateway keeps the producer alive for
`SCREEN_STREAM_IDLE_TIMEOUT_SECONDS` (10 seconds by default). Acquiring the
same device during that window reuses the active session; otherwise the
Gateway stops the producer when the idle timeout expires.

Core retains `/api/v1/automation/devices/{device_id}/streams` and the existing FE-facing operations/permissions, but requests now go to the independent Stream API. The private status endpoint queries both actual processes; it carries no viewer credentials. Core overlays readiness/state on its existing device and Infrastructure responses. ADB commands, internal Agent relay, producer IPC, Gateway internal REST, and ingest
WS remain internal. `auto.device.view` controls viewing; `auto.device.control`
is scoped into viewer sessions and enforced by the Gateway.

Realtime media volume, brightness, and power controls use the same viewer
WebSocket and are applied by the Master producer. Volume targets Android's
media stream. Changing brightness switches Android from automatic to manual
brightness before applying the requested level; producer state responses are
the authoritative values shown by viewers.

Primary Master platforms are macOS and Linux. Android as Master is best-effort.


## Configuration / deployment

- Start Core + DB as usual and Automation with `make automation-run` for discovery. Start Stream separately with `make stream-run` or use `make run` for all processes. Stream itself can start without Automation, but new captures need its verified target endpoint. Existing sessions can be reused/released even if Automation is stopped.
- Core `STREAM_SERVICE_URL` defaults to `http://127.0.0.1:8302`; configure the same `STREAM_SERVICE_TOKEN` for Core, Automation and Stream. Use independent strong private tokens of at least 32 characters in production (including `SCREEN_STREAM_INTERNAL_TOKEN` for Gateway); the documented defaults are local development only. For make targets supply matching env/Make variables (Node processes read process environment, not the Python .env file). Keep internal binds loopback and never expose the API, Gateway internal/ingest or IPC externally.
- `SCREEN_STREAM_GATEWAY_PUBLIC_URL` addresses the viewer; producer ingest uses the internal Gateway URL. Automation and producer must use the same Master-local ADB server. Do not expose raw ADB or use a public ingress as ADB.
- If Stream is not reachable, Core reports stream unavailable but inventory, health and provisioning continue. USB linking checks both actual stream processes via Core; an unknown state fails closed. For an intentionally absent service, stop **all** Stream processes before setting Core `STREAM_SERVICE_ENABLED=false`. Never use the flag to bypass an active-session guard.
- No migration or public UI/API contract changes. The private target/Producer contract requires coordinated upgrade of Automation + Stream API/Gateway/Producer. Old session tokens are transient and cannot survive the cutover; close viewers, stop the previous Automation bundle, install Stream dependencies into the new path, start Automation and Stream separately, then reconnect viewers. Rolling back reverses this sequence.

## Verification

Run from this directory `python -m unittest discover -s tests -v` in an environment with the declared Python dependencies. After building both Node packages, run `STREAM_PROCESS_SMOKE=1 python -m unittest discover -s tests -v` (requires websockets in the test environment; uses private ephemeral ports, a target stub and mock adapter only). Use `STREAM_GATEWAY_SMOKE=1 python -m unittest discover -s tests -v` for Gateway-only real WebSocket relay and permission tests. These tests exercise protocol plumbing, not H.264 decoding or real ADB. Owner checks on approved USB and LAN hardware are still required, including touch/navigation, volume/brightness, audio, reconnect and last-viewer cleanup. Owner WAN/Tailscale hardware acceptance is also required; fixture tests do not certify video over WAN. No local Playwright; browser suites run in GitHub CI.
