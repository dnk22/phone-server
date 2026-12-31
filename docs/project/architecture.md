# Architecture — current and target boundaries

## Authority and invariants

The approved [connectivity and independent extension target](connectivity-extensions.md) governs the next refactor; current runtime descriptions below remain baseline until phase integration. Use this document for project-wide decisions; follow the domain contracts and approved checkpoint deltas linked below for detailed behavior. Current source includes the owner-approved independent Stream service; target profiles and WAN still require separate deployment verification.

- Exactly one logical Master deployment; no election, multi-Master, HA or cluster of Masters. A Master can move between suitable hosts after explicit cutover and tested recovery. Host roles can coexist; do not conflate enrollment with Master authorization.
- Web is the operator UI; Core FastAPI is the public authorization boundary for user APIs. Auth/RBAC and scoped permissions are enforced server-side; Agent enrollment and transport use separate per-installation credentials. Never expose internal service APIs, Gateway ingest/control internals, raw ADB, producer IPC, SSH or PostgreSQL as public interfaces.
- Core owns durable identity/enrollment, credentials, catalog and deployment jobs/audit in dedicated PostgreSQL. Automation owns live Agent/USB presence, telemetry cache and fixed operation execution. Do not duplicate registry, canonical identity or persistent writers.
- Agent is independent, headless, outbound-only. Native Termux Python and OpenSSH; runit supervises device-agent and sshd by default. Agent collects local status offline; local recovery works without Master. Other apps and runtimes are independently managed and not mandatory.
- Keep security and recovery invariants from [Device Agent architecture](../device-agent-v2/architecture.md), [contracts](../device-agent-v2/contracts.md) and [DA-13–15 extension](../device-agent-v2/da-13-15-unified-infrastructure.md). No arbitrary command/package API, default root, insecure credentials, permission bypass or blind replay of mutating jobs. Root telemetry is separate local opt-in only.

## Current process and dependency map

```mermaid
flowchart LR
  B[Browser / Web] -->|user API| C[Core FastAPI]
  A[Device Agent] -->|authenticated enrollment/WSS| C
  C --> DB[(Dedicated PostgreSQL)]
  C <-->|internal API and Agent relay| AU[Automation API]
  C -->|internal API| M[Multimedia]
  C -->|authorized session API| S[Stream API]
  S -->|verified live ADB target| AU
  S -->|session management| G[Stream Gateway]
  S -->|local Unix socket| P[Stream Producer]
  P <-->|ADB / scrcpy USB or reachable private LAN| D[Android device]
  P <-->|media/control| G
  B <-->|scoped viewer WebSocket| G
```

Stream owns session/token/lifecycle in memory, while Automation supplies a verified target for new capture. The viewer connects to a scoped Gateway endpoint after Core authorization; video frames do not pass through Core, Python Automation or Python Agent. The diagram describes logical relationships, not a public endpoint configuration. Agent presence over WSS does **not** establish ADB reachability. Unified Infrastructure retains enrolled offline nodes using Core persistence, while USB-only presence and Automation's live registry are ephemeral. No fabricated online/health status. Confirmed physical links reconcile USB and Agent identity; never infer from IP/model/name.

| Component | Current source | Current process / boundary |
| --- | --- | --- |
| Web | `web/` | React/Vite/TypeScript; dev 5173 |
| Core | `backend-master/fast-api/` | FastAPI; dev 8000; dedicated Agent listener via `make agent-ingress`, TLS 8443 |
| Automation | `backend-master/services/automation/` | Python/FastAPI, internal loopback 8300 |
| Stream API | `backend-master/services/stream/` | Python/FastAPI, loopback 8302, session coordination |
| Stream Gateway | stream/`gateway/` | Node, 8301; scoped viewer, session/relay/control |
| Stream Producer | stream/`producer/` | Node, local Unix socket; Master-side ADB/scrcpy, capture/control |
| Multimedia | `backend-master/services/multimedia/` | Python/FastAPI 8200; private service, Video Download |
| PostgreSQL | `deploy/postgresql/` tools; private data outside repo | Preferred loopback 5433, OS-managed, no application supervision |
| Agent | `device-agent/`, `deploy/device-agent/termux/` | Native Python/Termux, outbound only, device-local runit lifecycle |
| Shared protocol | `shared/contracts/screen-stream/` | Shared typed wire contract (not a deployable service) |
| AI / LLM | `services/ai-gateway/`, `runtimes/llm/` under backend-master | Scaffolds; no running service/integration |

Ports/paths above are development defaults, not production public ingress. Check actual [Makefile](../../Makefile), per-service README and configs before running. Current `make run` starts seven application processes, `make automation-run` runs only Automation, and `make stream-run` starts the independent three-process Stream unit; PostgreSQL and Agent lifecycle are separate. Makefile's dev host bindings are not a production security policy.

## Deployment model (target)

```text
backend-master/
  fast-api/            # mandatory for a Master
  services/
    automation/        # optional domain capability
    multimedia/        # optional Video Download
    stream/            # optional Stream API + Gateway + Producer
      gateway/
      producer/
    ai-gateway/        # existing scaffold only
  runtimes/
    llm/               # existing scaffold only
web/                   # independent UI
device-agent/          # independent node footprint
deploy/                # platform deployment and DB tooling
shared/                # shared contracts/config required by selected modules
```

| Profile | Deploy | Important limitations |
| --- | --- | --- |
| Agent-only VPS-like node | Device Agent + native Termux/SSH/runit; optional independent apps | No Master/DB/Node.js requirement |
| Core-only Master | Core, dedicated local PostgreSQL and required config/contracts/deps | Account/auth/catalog/inventory persistence; live Agent presence and device actions currently need Automation. Verify graceful degradation and startup independently; not yet a certified profile. |
| Master with Web | Core + DB + Web | UI features reflect actual reachable optional capabilities, not just installed code |
| Master with device management | Core + DB + Automation, selected Agent nodes | No stream dependency; viewer capability unavailable unless Stream is running |
| Master with screen/control | Core + DB + Automation + Stream; Web optional | Same Master-local ADB server; separate start/stop; USB/LAN regression must be observed |
| All-in-one | Core + DB + Web + selected Automation/Stream/Multimedia; Agent optional | Suitable host must support actual dependencies/tools |
| Distributed service hosts | One Core + DB authority; optionally selected services on other hosts | Current internal loopback and producer Unix IPC assume co-location; network contracts/auth/lifecycle need deliberate verification. No claim this works today. |

Service separation means independently selectable install/start/stop/build/deploy, dependencies and config; explicit authenticated communication contracts; bounded errors, no mandatory initialization of missing unrelated service, and failure isolation. Core remains a single logical authority. Shared source does not mean shared runtime. Optional service absence must yield honest unavailable/disabled features, not fake success or broader authorization. Stream missing does not affect Automation inventory or provisioning; new streams need Automation target resolution. Core uses a separate private Stream token and status checks, including fail-closed USB linking when configured Stream is unavailable. No mandatory service discovery, Kubernetes, broker or per-service database server. Retain the independently startable Stream API, Gateway and Producer; HTTP request IDs are correlation only, internal HTTP clients reuse bounded connection pools, and existing loopback/token enforcement remains unchanged. Keep ownership explicit; storage stays local to the Master under the approved database decision unless changed separately.

## WAN direction and safety boundary

Target operator path: browser outside LAN -> HTTPS/WSS public ingress (Cloudflare Tunnel is the discussed option) -> Master Web/public API and explicitly scoped stream viewer endpoint. Separately each remote Agent initiates authenticated outbound connection to the Master. That provides node presence, not a media data plane.

Two problems must be solved independently: (1) browser-to-Master ingress, (2) secure Master/Stream-to-device reachability or a device-side media producer. The owner selected Tailscale-first private overlay for the first WAN stream transport, optional Cloudflare Master ingress, and retained the Master Producer; see the [approved target](connectivity-extensions.md). CE-05 implements conditional verified private Tailscale ADB using owner-assisted Wireless debugging TLS; real overlay ADB, video, latency and recovery remain unverified. Do not expose raw ADB or open inbound Agent services to make WAN work. No direct browser-to-device authorization bypass. Existing USB/private-LAN scrcpy, WebCodecs, session tokens and permission split must regress successfully before and after a change. A Cloudflare Worker for another workload, TLS listener or WAN heartbeat is not evidence of public production deployment.

## Infrastructure and engineering

- Dedicated local PostgreSQL with separate private PGDATA, SCRAM, non-superuser app role, migration and backup/restore; never operate unrelated 5432. Postgres.app owns macOS lifecycle; native manager elsewhere. Backend/Agent must not manage DB start/stop. See [database](../device-agent-v2/database.md) and [deployment guide](../../deploy/postgresql/README.md).
- Agent deployment uses managed release/installer, verified target, public signing artifacts and hashes, safe idempotence/recovery. DA-13–15 allows fixed Master-controlled USB operations only within the approved profile; browser confirmation initiates verification, not proof.
- Keep domains coherent and typed, prefer minimal feature modules and reuse existing code; avoid speculative abstractions or empty services. Keep auth, permission catalog, navigation, generated OpenAPI and shared contracts consistent. Use existing dependency conventions/lockfiles; do not rewrite unrelated locks. No secrets or logs containing sensitive data in Git.
- Workload/host feasibility must be demonstrated separately from source structure. Native Termux restrictions and desktop dependencies may prevent arbitrary services from running on Android.

## Scope after this documentation consolidation

Independent Stream lifecycle is implemented in source per owner approval; see [Stream Service decision, operations and verification](../../backend-master/services/stream/README.md). No DB schema change; CE-05 adds the verified network resolver and setup-only catalog entry without an on-device Producer. The approved connectivity/extension program is now tracked in the [execution roadmap](../../execution/roadmap.md). Real USB/LAN regression, browser checks and deployment hygiene remain open; WAN transport and extension implementation/acceptance are tracked separately in execution. Historical acceptance and exclusions remain recorded in the V2 program; external integrations removed in [PR #8 notes](../external-runtime-removal.md).
