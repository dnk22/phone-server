# Phone Server — project overview

## Purpose

Build a self-hosted device infrastructure platform, centered on a reusable physical Android/Termux server node. A phone can act like a small VPS for the owner's services, development workloads and automation; other supported hosts (currently the Mac Master) may run the same logical roles where their platform supports them. This is **not** a virtual machine provider, a hypervisor, a public hosting marketplace or a cluster scheduler. The node is a physical host; VPS-like describes how its resources are used and managed.

The owner wants a central web dashboard accessible from outside the LAN in the future, showing enrolled nodes, health, availability, service state, and authorized screen/control capabilities. A selected capable node can eventually host the Master Backend and Web itself, so the Mac need not remain the permanent Master. External access through Cloudflare is a desired deployment topology, not proof that WAN device streaming or remote ADB has already been implemented.

## Roles, not device types

| Role | Responsibilities | Relationship |
| --- | --- | --- |
| Managed node | Native Termux runtime, stable identity, SSH, runit, boot/recovery and workloads | Independent of the Master being online |
| Device Agent | Headless Python management/telemetry client with outbound authenticated connection | Runs at managed node; does not own central UI or video relay |
| Master Host | One selected suitable machine running the logical Master, local dedicated PostgreSQL, selected services and optionally Web | May coexist with a Device Agent; not every node is a Master |
| Web operator | Browser-based administration and permitted device interactions | Connects to Master public boundary; no direct raw device interfaces |
| Optional service host | Machine running a selected service or workload | Deployment independence is the target; compatibility and transport must be verified per service |

A standalone node can run unrelated apps (for example a web/backend development workload or a local database) without the platform installing or supervising them. A machine may be only an Agent, only a Master, or both; enrollment does not automatically assign workloads or give shell access. Root is not a baseline requirement. Native Termux, not Debian/PRoot, is the Agent baseline; Debian, Node tooling, databases and workloads are optional. Platform feasibility (ABI, native dependencies, memory, storage, networking, Android background/boot restrictions) must be tested for each host profile.

## Product capability map

- Infrastructure: unified node inventory (USB and enrolled Agent), canonical identity, health/network, core services, logs, scoped provisioning and recovery.
- Control: authorization-aware screen viewing and supported controls, local USB and reachable private LAN via scrcpy today.
- Core platform: account/auth/session, authorization and permission catalog, product/feature/plan/subscription/navigation, durable device enrollment and audit/deployment records.
- Optional workloads: Automation domain services, Stream (USB/verified LAN/scoped private-Tailscale screen/control) and Multimedia (Video Download). Future AI Gateway/LLM directories are scaffolds only. External-editor integrations n8n and ComfyUI have been removed; no built-in replacement orchestrator is authorized.
- Direction: private WAN screen/control resolver and independent Stream lifecycle implemented in source, flexible Master deployment and verified remote access; approved target: Tailscale-first optional private WAN, optional Cloudflare ingress, Master-side Producer and independent extensions; see [connectivity and extensions](connectivity-extensions.md). No claim of runtime acceptance.

## Current baseline and direction

PR #9 established the documentation baseline; the owner-approved Stream split updates the current source architecture. Code presence, Git integration and physical acceptance are distinct.

| Area | Current state | Agreed direction / open gate |
| --- | --- | --- |
| Device Agent V2 | Implemented, K20 and Mi 8 Lite observations recorded in V2 evidence | Preserve native runit/SSH; remaining physical update, rollback and uninstall gates stay open |
| PostgreSQL | Dedicated local cluster on Mac, 5433 preferred; Postgres.app owner | Portable single-Master deployment with native supervisor on other supported hosts; no cloud fallback |
| Core API and Web | Separate processes; Core authorization/public boundary | Core-only deployment and optional capabilities must remain functional; verify absent-service behavior before declaring complete |
| Automation | Separate Python process; also owns live presence and provisioning execution | Optional service as a deployment unit; preserve required dependency for current Agent management and device features |
| Screen streaming | Separate Stream API, Gateway and Producer under services/stream; Master-local ADB/scrcpy, Automation resolves live targets | USB/LAN hardware regression pending; Tailscale-first resolver implemented conditionally; real WAN capture pending |
| Multimedia | Independent Video Download service | Keep unchanged except scoped integrations explicitly removed |
| External runtime cleanup | PR #8 merged; migration 0016 and code cleanup tested in isolated DB | No n8n/ComfyUI integration; owner live verification not inferred from merge |
| Public WAN / Master on Android | Not accepted or deployed by this consolidation | CE roadmap approved; target-host smoke tests still required |

Read [Architecture](architecture.md) for exact service boundaries and profiles; [documentation graph](../README.md) for implementation routes. [V2 roadmap](../device-agent-v2/roadmap.md) and [acceptance](../device-agent-v2/acceptance.md) remain the sources for historical checkpoint status. The [CE execution roadmap](../../execution/roadmap.md) records scope and ordered gates; this overview alone is not physical acceptance.
