# Connectivity and independent extensions — approved target

Decision: APPROVED by owner on 2026-12-29. This is the long-lived architecture/contract; implementation status and acceptance are in [execution](../../execution/roadmap.md). This scoped delta supersedes fixed single-origin and static LAN/WAN classification as target design only; V2 contracts remain the current wire contract until a compatible implementation is integrated. Preserve historical acceptance and protected devices.

## Product and ownership

One logical Master; many physical nodes. USB-authorized devices appear with basic ADB-derived inventory and can stream before enrollment. Deploy the existing complete native Device Agent, runit and key-only SSH as today. Managed nodes retain the same canonical device ID and installation ID through transport changes; USB association remains explicitly verified, never inferred from an address, hardware model or display name.

Core owns durable node/Master identity, credentials, permissions, extension catalog, deployment jobs and audit; Automation owns live presence, authorized endpoint resolution and fixed operation execution; native Agent owns outbound management channel, local telemetry and bounded allowlisted management actions. Stream Service remains an optional Master-side API, Gateway and Producer and owns capture sessions and viewer/control authorization. Multimedia untouched. No new mandatory broker, package manager, plugin loader, inbound Agent API, root grant, VM, or Local Producer.

An extension is a separately deployable, independently versioned setup/service, not Python code imported by Agent. Agent and extensions must not have mandatory runtime dependencies on each other. Management through Master can be unavailable while Agent is offline; a connectivity extension can be the only usable management path, so removing it requires recovery confirmation. Existing SSH/runit remain part of the default Agent profile for this program.

## Master identity and endpoint trust

- Introduce a durable logical Master ID and authentication key/trust profile persisted with the Master authority, not tied to IP, port or hostname; backup and restore with Core. A separate stable key can prove identity across endpoint changes; TLS verification remains mandatory for each non-loopback HTTPS/WSS endpoint.
- First enrollment remains admin-authorized (short-lived one-use invitation bound to target when USB verified). USB setup supplies authenticated Master trust information; manual setup confirms trusted fingerprint/profile out of band. LAN advertisements and DNS answers are untrusted endpoint candidates only; never send an invitation, Agent bearer credential, proof or private data to an unverified candidate.
- Candidate verification must prove possession of the enrolled Master identity key using a fresh challenge and binding to intended endpoint and protocol; verify TLS hostname/CA and intended Master ID before sending credentials. An endpoint URI and a claimed UUID alone are not proof. Disallow redirects to another origin. Never turn off TLS or silently trust an unfamiliar key.
- Introduce compatible trust bootstrap on the existing authenticated/pinned origin for V2 installations; upgrade Master first, preserve existing agent_id, device_id, proof, credential and USB mapping. Atomic versioned state write preserves prior valid state on failure, supports rollback and explicit authorized recovery. Legacy agents remain on the original origin, do not attempt new-origin fallback without trust migration. Key rotation and relocation require an authenticated, auditable operator workflow; missing/lost key requires explicit recovery, not silent reenrollment. No automatic credential rotation on network change.
- Endpoint candidates have source (USB, discovery, configured LAN DNS, private overlay, configured HTTPS/WSS), timestamp, scoped interface/path, verification and reachability per capability. Resolve DNS fresh; reject disallowed addresses, public raw SSH/ADB, stale or mismatched identities. Bind probing to authorized network scope; do not add an arbitrary Master-side URL/host/port probe or accept endpoint reports as authority.
- Maintain one authenticated current management session per installation. Epoch/session binding rejects stale commands, acknowledgments and endpoint updates. Bounded retry with backoff/jitter, no replay of uncertain mutating actions. Persist trusted profile and last successful candidate, not ephemeral addresses as identity. Agent collects offline; reconnect sends fresh snapshot promptly, endpoint changes invalidate stale reachability without duplicating node. Prefer a healthy route; avoid continuous switching or interruption of healthy streams merely because a preferred route appears.

## Transports and capability resolution

USB, LAN, WAN are paths, not node types. Management, SSH and stream select independently; expose separate unknown/stale/unavailable/ready states with observation time and reason. Agent presence is not proof that SSH or ADB is reachable. Local sshd liveness is not remote SSH readiness. ADB connect success alone is not proof of canonical device association. Preserve existing view/control separation and fixed command allowlist.

| Path | Management | SSH and screen/control |
| --- | --- | --- |
| USB | Existing provisioning; prototype ADB reverse forwarding to authenticated TLS endpoint; no public binding or weakening TLS | Authorized USB ADB remains supported, even without Agent; fixed recovery forwarding where already verified |
| LAN | Discover Master over mDNS/DNS-SD (proposed service type _phone-master._tcp.local.); manual hostname fallback when multicast blocked | Verify new SSH host key against stored verified key, ADB authorization and canonical target; refresh on IP/port change; reject wrong device |
| WAN private | Tailscale first when opted in, approved tailnet/node and policy; overlay endpoints distinct from LAN | Private authorized overlay only; verify real ADB reachability, identity, pairing, relay/direct, platform support and host-key continuity |
| WAN public ingress | Optional operator-configured Cloudflare Tunnel on Master for scoped HTTPS/WSS | No public raw ADB/SSH; public Agent ingress alone never implies remote SSH or stream availability |

Default route ranking is USB if an authenticated management path is actually available, LAN, configured Tailscale, then configured public HTTPS/WSS. Preserve healthy sessions and apply bounded failover hysteresis. Tailscale is the preferred *WAN* provider, not mandatory or assumed installed. Overlay address (including CGNAT address range) is not inherently trusted: require verified provider membership and scoped policy; LAN RFC1918 addresses alone do not prove same site. Reject cross-target probing/port forwarding and arbitrary user-provided network destinations. No broad subnet routes by default.

On LAN, advertise only non-secret service hints. If no Master discovered, report not found and allow manual configuration; no scanning entire LAN, no silent adoption. Test actual Termux multicast and Android wireless debugging pairing/recovery. ADB may turn off or change port when Wi-Fi/reboot changes; assisted local pairing where necessary, no force root or bypass Android protections. For USB reverse, prove authenticated TLS and cleanup of forwarding when unplugged before enabling it; keep existing native provisioning operational. No automatic switch of an active stream without cleanup/re-auth/reacquisition of canonical target; report reconnecting and allow viewer rejoin.

## Extension deployment contract

Operator uses Web within existing RBAC boundary (no new public CLI is required). Core owns reviewed catalog with stable extension ID, version, supported platform, declared dependencies, capabilities, supported operations, artifact provenance/digest, configuration schema and recovery requirements. This metadata is not installation/health evidence. Deploy setup packages independently under deploy/extensions/<id>/; each may provide fixed install/setup/configure/update/uninstall/status and lifecycle operations if applicable. No empty placeholders, generic arbitrary shell/package execution or arbitrary remote script upload; versioned allowlisted scripts/artifacts reviewed in repo and authenticated, arguments typed and validated, no shell interpolation. Reuse existing deployment job records and supervisor/native lifecycle as applicable; do not create another supervisor. Stage changes, validate provenance and platform preflight, use safe idempotence, serialize conflicting per-node changes, audit target/action/result, enforce permissions and deadlines; reconcile uncertain side effects before retries. Keep secrets out of manifests, logs, browser responses and Git.

State separates installed/version, enabled, configured, running (not applicable for setup-only extensions), health, capability readiness and last observation. Distinguish absent versus unavailable/unknown when Agent offline. Unsupported/missing/conflicting prerequisite returns an actionable error or WAITING_FOR_USER with fixed local steps and re-verification; do not fabricate success from clicks. Preserve data, identities, local operator access, and unrelated apps; before a destructive action or removing the only viable management path require explicit approval and verified independent recovery. Preserve existing default SSH and runit profile unchanged.

- Stream: setup-only capability. Master Producer continues to provision compatible scrcpy server on demand; no Node.js/producer/always-on capture installed on phone. Verify ADB readiness/authorization and safe endpoint; USB-only screen control does not require extension install or Agent. Stop/cleanup sessions before changing transport. User capture permission must be enforced where applicable. No Local Producer in scope.
- Tailscale: preferred opt-in WAN connectivity setup. Native platform support, Android consent and tailnet enrollment are assisted; verify actual scoped membership, allowed destinations, readiness and ability to recover before considering it configured. No automated account enrollment secrets or root.
- Cloudflare: optional Master public ingress setup; node-side tunnel only for explicitly chosen supported host use case, not required for Agent outbound traffic. No automatic tunnel creation/account credentials/DNS mutations or exposing raw device services. Verify platform and operator authorization before offering setup.

## Implementation boundary

Use the [execution workspace](../../execution/README.md) for assigned task scope, sequencing, status, verification and handoff. This document defines the enduring target, not the execution roadmap. Current implementation and operator configuration are documented in the [Core](../../backend-master/fast-api/README.md#ce-01-verified-master-endpoint-fallback) and [Agent](../../device-agent/README.md#ce-01--verified-master-endpoint-fallback) READMEs. Do not infer runtime or physical acceptance from this contract. Historical V2 evidence remains unchanged.


### CE-05 transport contract

The Stream extension is setup-only and reports capability readiness rather than
installed/running package state. Master Producer remains the capture owner.
New network captures require fresh scoped authenticated ingress, pinned SSH
identity, persisted confirmed USB association and actual authorized ADB.
Tailscale is separately opted in per device and uses Android Wireless debugging
TLS only; no legacy 5555 on WAN. Private LAN permits previously provisioned
5555 only on the CE-02 scoped route. The native pairing process is owner-assisted;
no automatic toggles or pairing secrets in Web. Network target resolution
refreshes dynamic ports and rejects mismatches; a session never changes targets
mid-capture. USB discovery identifies actual USB ADB rather than mDNS serials.
See the [reviewed Stream setup guide](../../deploy/extensions/stream/README.md).


### Approved Web management delta (CE-06)

Retain Infrastructure Nodes as the single inventory and existing expanded
viewer/layout; auto-acquire only when the canonical node is expanded, stream
readiness is fresh and the actor is authorized. Keep a separate Extensions
tab for the reviewed capability/service catalog and persistent jobs, and a
Network tab for independent observations and bounded policy. Preserve healthy
capture/management paths and pause viewer acquisition during conflicting edits.

Core is authoritative for versioned, audited, per-node desired network policy;
Automation applies the policy through authenticated internal reads and proves
actual reachability separately. Operators may configure per-node scoped LAN
access and private Tailscale stream opt-in through typed system-admin APIs.
Host-level opt-in, route/interface scope, native provider binding and ACL,
Master identity and approved HTTPS origins remain operator-owned trust
boundaries, not editable arbitrary Web config. Legacy settings are inherited
until explicit change; stale/unavailable policy cannot reauthorize a denied
route. A policy save is not proof of application, device configuration or
actual connectivity. Desired LAN discovery and manual fallback selection are
prepared from explicitly approved origins and applied via assisted trusted
local setup; no automatic Agent config/credential overwrite or provider
account mutation. Actual observations remain separate. Refuse conflicting
active sessions/jobs and protect independent recovery before disruptive
changes; preserve USB-only viewing and existing permissions. The execution
task defines implementation details and test gates; this is a design delta,
not a claim of runtime acceptance.

### CE-06 implementation boundaries

The Core desired policy is persisted in `agent_network_policies` and request receipts in
`agent_network_receipts` (Alembic revision `20261230_0017`). Enable only after upgrading both
Core and Automation, applying the migration, and verifying the shared internal key and loopback.
`AGENT_WEB_NETWORK_POLICY_ENABLED=false` by default; configure
`AGENT_WEB_LAN_ORIGINS` and `AGENT_WEB_PUBLIC_ORIGINS` as separately classified subsets
of the existing `AGENT_MASTER_ORIGINS` approved HTTPS catalog. No browser-entered address
is accepted. An empty successful snapshot inherits the legacy allowlists; a failed/stale
authenticated snapshot blocks governed network acquisition. USB and Agent management remain independent.
Disable after adoption only with assisted recovery: managed rows fail closed, not back to legacy
allowlists. Downgrade refuses to discard existing policy rows. Reconcile manually with the
operator before any destructive downgrade.

Core fences policy, USB association, deployment admission and Stream creation per canonical node
using short PostgreSQL transaction advisory locks and durable per-node admission reservations. Commit the reservation before remote I/O; all competing admissions fail closed while reserved. Stream status includes in-flight target acquisition. An uncertain Stream mutation or crashed reservation is never automatically expired/replayed: reconcile under the operator-only recovery procedure in the optimization acceptance task.
Automation consumes policy revisions and invalidates stale network ADB proofs. Desired discovery/fallback
is **prepared only**, not an Agent command. The Web exposes editable settings for authorized admins,
catalog-driven extension jobs and independently observed management, SSH and Stream readiness.
Pause releases the local WebSocket; actual Gateway/Producer cleanup must be verified before a
conflicting operation, including when other viewers remain connected.
