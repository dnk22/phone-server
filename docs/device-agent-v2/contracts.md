# V2 protocol and Master contracts
Approved direction; DA-02/03 finalize concrete typed schemas, fixtures and DB ownership. Replace V1 on both ends; no compatibility.
## Identity and inventory
agent_id is a random stable installation ID stored atomically, preserved on reboot/update, never hostname/IP-derived. device_id is canonical Master ID. physical_id is optional corroborated hardware identity for USB dedup, not a trusted claim from any Agent; do not expose raw ID publicly. Device name is display metadata. master_host describes workload, never grants permissions. Local/LAN/WAN describes topology.
Persist enrolled inventory, enrollment state, per-Agent credential hash, last_seen and audit events in local self-hosted PostgreSQL on the Master host (DA-00.5; see [database.md](database.md)); one owner for inventory operations, existing Alembic migration infrastructure. Active WS, current session, latest telemetry and pending commands stay in memory. On Master restart online resets until real authenticated ready handshake. Offline enrolled nodes remain visible; USB-only devices retain live discovery; loss of USB/Agent presence must not erase enrollment. Offline snapshots stale/unavailable, not fabricated zero.
## Enrollment and transport
One MASTER_URL origin and AGENT_NAME; documented enrollment inputs. Replace old env names and update Makefile/docs together. Admin-issued scoped, expiring, preferably one-use enrollment token; atomic replay/expiry checks. Master issues separate high-entropy credential per installation, stored as hash on Master and restricted private state on Agent. Safe lost-response recovery; retries never duplicate inventory. Invalid/revoked credential fails closed; explicit revoke/re-enroll. Never shared dev token as long-lived credential, secrets in source/logs or command-line echo.
Suggested POST /api/v1/device-agents/enroll and /ws/v1/device-agents; if HTTP bootstrap remains, authenticate with per-Agent credential, not fresh enrollment per reconnect. Master returns WS path, Agent resolves ws/wss from configured origin; reject cross-origin/absolute/malformed paths and untrusted redirects. TLS verification required. Loopback HTTP/WS allowed; explicit opt-in isolated trusted LAN development mode with disposable credentials for Mac/K20 only; production non-loopback HTTPS/WSS. Expose only Agent endpoints via restricted listener/ingress; no internal Automation routes, Gateway ingest/REST, ADB or DB exposed. K20 LAN 192.154.19.0/24 not RFC1918; never bypass private-ADB policy; router changes separate.
## Protocol and lifecycle
Versioned bounded typed messages: hello (M->A), ready (A->M), ready.ack (M->A), heartbeat (A->M), command (M->A), command.result (A->M), error (either). Validate both ends. Authenticate identity before ready/online; handshake/IO timeouts; latest valid connection supersedes old, old session cannot mutate presence. Exponential backoff+jitter with bounded maximum; reset after stable connection, reconnect without enrollment. Bound frames/concurrency, serialize sends as needed, cancel tasks on disconnect; isolate commands from heartbeat. Last_seen uses current authenticated session and Master receive time; heartbeat default 10s, expiry 30s. Reject malformed/version-mismatch messages. Document exact schemas and fixtures.
## Telemetry
Independent local collectors/cache even offline, reuse existing correct normalized health logic. Ready/change: device model/OS/arch, Agent version, capabilities, boot config. ~10s: presence, CPU/frequency, RAM total/available/used, battery/charging/temp, uptime, network/interface/IP, SSH port/local probe, supervisor and Core services (desired/enabled vs observed, checked_at). ~60s: storage physical vs usable/free. Logs on request only, no package list every heartbeat. Unavailable/unsupported/unknown distinct from down, no invented metrics or root just for metrics. SSH local probe not proof remote reachability. Boot configured != verified reboot. No historical metrics DB.
## Commands
Initial allowlist: device.info, device.health, network.status, service.list, service.status, service.restart (sshd only initially), logs.tail (Core names), agent.version. Use heartbeat for routine reads. No arbitrary shell, root escalation, package/app commands, remote stop/disable SSH or supervisor restart. Agent self-restart deferred or only considered successful after verified reconnection. Envelope: protocol_version, unique command_id, typed action/params, authenticated target/session, bounded deadline. Master RBAC and target binding; Agent independent allowlist and fixed argv (no shell interpolation). Bounded concurrent execution outside heartbeat; correlation, result/error/timeout/offline and bounded dedup/replay prevention; no blind retries of uncertain side effects. Audit actor/action/target/time/outcome, no secrets or raw logs. Logs limited lines/bytes, allowlisted paths, prevent traversal/symlink escape, redact secrets.
## Master/UI
Core REST user-facing APIs: node list/detail, latest health/core/network, bounded logs, SSH restart. Automation internal dispatch; distinct view/control/log permissions in catalog/RBAC/navigation. Infrastructure Overview/Nodes includes enrolled offline nodes, Automation retains live/reachable view, shared canonical inventory. Poll Master initially. Existing screen-stream/ADB protocol unchanged except needed identity integration. WAN presence not WAN ADB reachability.
## Security gates
Reject wrong/expired/replayed/revoked credentials, duplicate identity misuse, cross-origin paths, stale session, mismatched target/version, unauthorized command/logs, oversized messages. Separate credentials per device; revoke disposable test Agent only. No credentials committed or logged.

## Implementation details

System-admin invitations are issued at `POST /api/v1/infrastructure/invitations`.
The optional `usb_device_id` must be present on live USB at issue time.
The enrollment body accepts `agent_id` (UUIDv4), `name` (1–80 characters)
and `proof` (43 base64url characters). A successful reply contains
`agent_id`, `device_id`, `credential` and `ws_path`. The credential is
derived using HMAC with domain separation for retries with the same proof.
The database keeps the credential digest. Revocation clears it and expires
open invitations. The `/nodes/{device_id}/reissue` endpoint issues a
replacement invitation for the same revoked installation. Keep the
installation ID and proof when applying it.

The shared WebSocket envelope contains `type`, `protocol_version` (2),
`agent_id`, `device_id` and `session_id`. Ready and heartbeat also carry
`snapshot` with `checked_at`, `device`, `network`, `health` and
`services`. Commands carry `action`, `params`, `command_id` and a
Unix-seconds `deadline`. Results carry `command_id`, `ok` and `result`.
Automation sends internal `seen` acknowledgements to Core for last-seen
persistence. Core forwards ready acknowledgements to the Agent. The
Agent listener limits frames to 64 KiB. Automation dispatches at most four
commands per session. The Core API returns `online: null` when it cannot
query Automation, and returns `online: false` when Automation reports no
active session. Live actions are unavailable on stale or disconnected nodes.

View, log and control permissions are respectively `infra.nodes.view`,
`infra.nodes.logs` and `infra.nodes.control`. Audit, invitations,
reissue and revocation are system-admin operations. See generated
`backend-master/fast-api/openapi.json` for HTTP paths and schemas.

## Corrective P1 — confirmed USB reconciliation and dispatch freshness

An Agent-first enrollment retains its original canonical device ID, installation
ID and credential. When USB is attached later, a trusted local Master operator
confirms the association with the authorized ADB device ID. The additive
migration `20261213_0011` stores a unique USB association on the node and
records USB-scoped invitations. It does not guess physical identities or
rewrite existing IDs. Existing USB-first enrollments continue to deduplicate
by their original canonical hash; an operator can explicitly record that
self-association too. Revocation retains the association. Claims, linking,
revocation and reissue serialize identity mutations; an outstanding invitation
cannot create a duplicate after a link is confirmed.

Stop streams and do not create new streams during the linking operation. Obtain
the enrolled device ID from Infrastructure and the unlinked authorized USB
device ID from Automation. Physically verify that both represent the same phone.
On the trusted Master, with Core/Automation running:

```sh
cd backend-master/fast-api
.venv/bin/python -m app.scripts.bind_agent_usb \
  --device-id <enrolled-device-id> \
  --usb-device-id <authorized-usb-device-id> --confirm
```

The command uses the local protected DB configuration and writes an audit event
(`usb.bind`, local operator, actor null). It refuses absent USB devices, active
streams, revoked or unknown installations, and conflicting associations.
Restart Automation after binding (close streams first); its registry loads the
persisted mapping before USB discovery. No Agent redeployment or reenrollment
is necessary. The internal mapping endpoint is loopback-only, authenticated
with the existing inter-service key and excluded from public OpenAPI. Set
`CORE_INTERNAL_URL` on Automation when using a non-default Core port. On a cold
start with Agent integration enabled, discovery waits for the mapping instead
of publishing potentially duplicate USB identities. Standalone USB-only mode
without an Agent internal key remains unchanged.

Automation enforces freshness at command dispatch, not just in the UI.
A command is rejected with HTTP 409 before transmission if the current
session has no valid snapshot, snapshot age is outside -30 to 35 seconds, or
the last accepted heartbeat is at least 30 seconds old. The session guard
prevents selecting a session removed or replaced during dispatch. A command
result is still correlated by its unique ID and the pending entry is cleaned up.
