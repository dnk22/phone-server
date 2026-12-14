# DA-00 — Device Agent V2 architecture
Status: APPROVED, 2026-12-13. Baseline dev @ 63a3835498356aeaa0f6be3e620952fd59983f57. V2 implementation and development acceptance are recorded in [acceptance.md](acceptance.md#v2-development-acceptance).
## Goals
One reusable deployment on a supported Android/Termux device creates a minimal managed server node: SSH, boot/recovery, supervision, logging, health and central monitoring. The baseline V1 Agent provided HTTP registration, WS handshake/reconnect/heartbeat, device health and network; command handler is unsupported, installer and persistent identity absent. Master has memory-only live discovery. Replace inappropriate V1 architecture/contracts; no compatibility layer or parallel implementation. Preserve actual user data, optional apps and SSH access.
## Approved decisions
- Single logical Master deployment, multiple Agents. No HA, cluster or election. Master currently runs on Mac and is an optional independent application on any suitable host, including a managed device. Agent works independently of Master.
- Headless native Termux Python Agent; no local Web UI or HTTP server. Agent initiates authenticated HTTP enrollment and WebSocket. Local/LAN/WAN are connection topologies, not exclusive roles. Master Host may also be managed node and automation worker.
- Web Master is sole UI; Core FastAPI is user authorization/public boundary; Automation owns live Agent connections, device domain and command dispatch. Infrastructure and Automation share canonical identity. Self-hosted PostgreSQL local to the single Master (DA-00.5, currently Mac) replaces Supabase-hosted database and stores enrolled inventory/credentials; runtime sessions and latest metrics in memory. PostgreSQL runs in a project-dedicated database cluster (one instance, not HA), with its own data directory and configurable port (5433 preferred), reusable deployment under deploy/postgresql/ and no interference with other clusters. Postgres.app manages the dedicated instance on macOS. Other hosts use a native service manager. Storage and lifecycle remain independent of Master processes; BE is a client, not its process supervisor. Agent-only nodes do not install it.
- runit (termux-services) is OS-level supervisor, not replaced by Python watchdog. Default Core services ONLY device-agent and sshd. Health, network, logs and management are modules in one Agent process. Core scripts and recovery must function without Master, Internet or apps. Application-specific services may independently use runit, but installer never provisions/manages them.
- Core install: Termux, Python and necessary dependencies, Agent, OpenSSH, runit, Termux:Boot, Termux:Widget, boot/recovery scripts and logs. Git/dev tools, Debian/PRoot, Node/npm/pnpm, TesterLab, BE/DB, cloudflared and all workloads are optional. Keep existing K20 workloads intact. Do not require root, disable SELinux or weaken Android globally. Manual permissions/initial Termux launch/plugin pinning/unlock may be necessary.
- Configured Master origin; same-origin WS path. Non-loopback production HTTPS/WSS, per-Agent credential and enrollment, RBAC/allowlisted management; no arbitrary shell/package install/remote deploy.
## Source structure (direction, not mandatory empty folders)
device-agent/app/main.py; core/{config,errors,logging}; identity/; enrollment/; connection/; protocol/; modules/{device,health,network,services,logs,automation}/; execution/{dispatcher,handlers}; integrations/{android,runit,u2}; tests/; requirements.txt; README.md.
Replace toolkit where inappropriate; retain correct existing collectors and integrations. Functional-first, classes only for state/lifecycle (connection/cache/dispatcher), avoid factories/abstractions without need. Audit native dependencies including pydantic-core/Bionic; pin compatible dependencies; do not require Debian to run Agent.
deploy/device-agent/termux/{install.sh,update.sh,uninstall.sh,bootstrap.sh,services/,shortcuts/}. Separate platform deployment from Python application. No custom APK necessary.
## Target device layout
~/server/{agent/ (source/private venv),config/,state/,bootstrap.sh,ssh.sh,status.sh}; ~/bin/ (server-status,server-start,ssh-restart); ~/.ssh/; ~/.shortcuts/; ~/.termux/boot/; ~/apps/ only as needed. Standard $PREFIX/var/service/{device-agent,sshd}; $PREFIX/var/log/sv/ per-service logs subject to real layout. Respect existing layout and manifest ownership. No references to TesterLab in Core. Debian convenience alias may remain optional.
## Boot/lifecycle
Android boot -> Termux:Boot when Android permits -> idempotent bootstrap -> runit -> enabled Core and independently configured optional services. Agent begins local operation without waiting for Master, retries until ready. SSH and local status/recovery independent of Agent/Master. Restart SSH shortcut restores supervisor/SSH without touching apps; Server Status works offline. Respect intentional down/disable. Android force-stop or killing whole Termux cannot be repaired by runit alone; verify reboot/unlock and actual limitations.
## Master boundary
Core API -> internal Automation -> outbound Agent connection. Use local self-hosted PostgreSQL/Alembic per [database.md](database.md); define one inventory/credential owner at DA-02, prefer Core migration infrastructure and isolated node tables with Automation-owned operations. No duplicated writers/inventory. Do not expose entire Automation/Gateway service. Existing screen-stream protocol and USB/LAN automation preserved; only change related integration if required.
## Out of scope
Cloudflare/public ingress, WAN SSH/ADB overlay, web terminal, arbitrary shell, package/app orchestration, Docker, HA, history/time-series, AI/build orchestration. Android Master runtime feasibility is a later test, not V2 completion requirement.

## Approved architecture extension (DA-13–DA-15)
See [normative specification](da-13-15-unified-infrastructure.md). Supersedes historical Agent-only Infrastructure and remote-deploy exclusion solely for authorized, allowlisted Master-controlled provisioning/lifecycle. Core combines durable enrolled inventory with live USB/Agent presence from the same internal Automation registry. USB-only authorized devices can be online without Agent. Move existing streaming experience under Infrastructure and embed its shared viewport in Nodes. Core owns durable deployment jobs, RBAC and audit; internal Automation executes fixed verified installation operations using the existing Termux installer. No new physical service, generic shell, arbitrary package orchestration or inbound Agent endpoint. All previous trust, identity, recovery and data-preservation boundaries remain.

### DA-13–15 implementation
Automation publishes one internal inventory from the existing registry and
ready sessions. Core outer joins enrolled identities with authorized USB
observations using confirmed physical links. An unregistered USB row is
ephemeral. A revoked identity disables Agent routing even with USB present.
The canonical key also drives the shared Screen Streaming viewer. A panel
owns its WebSocket, the gateway owns last-viewer idle reclamation.

Core grants deployment separately from viewing and controlling the screen.
PostgreSQL holds checkpoints and a per-target exclusion index. A background
task executes one bounded fixed phase at a time through the loopback
Automation service. The latter takes a per-device file lock, checks explicit
USB serial, physical property and build fingerprint, and refuses the protected
K20. Only USB with a verified operator key and host pin is supported for
lifecycle. The local setup script contains public material only. A temporary
key-only sshd on device loopback supports setup, followed by managed SSH
on 18022. Root is outside the provisioning profile. A failed gate retains
the target lock until resolved or safely canceled. No new service is required.
