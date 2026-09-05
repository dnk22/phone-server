# Device Agent

The Device Agent is the Python-only Worker runtime for LAN/WAN devices. It owns:

- stable Worker/device identity
- Master configuration and HTTP bootstrap
- authenticated persistent WebSocket, reconnect, ready handshake, and heartbeat
- device, capability, and structured network metadata
- future U2/automation execution and secure network reachability boundaries

It does not run scrcpy, open a Gateway ingest WebSocket, or relay video.

```text
resolve Master -> HTTP bootstrap -> authenticated WS -> hello/ready -> heartbeat
```

Each heartbeat includes the latest cached health snapshot. Battery, CPU,
memory, and uptime refresh every `DEVICE_HEALTH_REFRESH_SECONDS` (10 seconds by
default); storage refreshes every `DEVICE_STORAGE_HEALTH_REFRESH_SECONDS` (60
seconds by default). Blocking platform reads run outside the WebSocket event
loop. Storage uses Android `/data`, with `/storage/emulated/0` as a fallback.
CPU usage uses consecutive `/proc/stat` samples; maximum cpufreq is cached.
Memory uses `MemTotal - MemAvailable`, with physical RAM normalized to a
conservative hardware tier. Storage prefers `dumpsys diskstats` so physical
capacity and device-level used space align more closely with Android Settings.

Use `DEVICE_AGENT_LINK=local|lan|wan`. `DEVICE_PHYSICAL_ID` should match Android
`ro.serialno` when automatic discovery is unavailable, allowing Master USB and
Agent presence to deduplicate into one live device.

LAN streaming requires ADB TCP/IP to be provisioned separately. Only then set:

```env
ADB_TCPIP_READY=true
ADB_TCPIP_PORT=5555
```

The Agent reports structured address candidates; the Master decides whether an
endpoint is private and reachable. Never expose raw ADB publicly. WAN presence
works over outbound WSS, while WAN streaming waits for a future secure overlay.

From the repository root:

```sh
make worker-install
make worker-run
```
