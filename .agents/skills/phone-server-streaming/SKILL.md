---
name: phone-server-streaming
description: Develop or verify screen streaming, ADB/scrcpy producer, Gateway, scoped viewer/control, shared protocol, USB/LAN regressions and approved WAN or service-boundary tasks.
---
# Stream workflow

- Follow harness and graph stream route. Read project architecture first to locate the optional Stream API, Gateway and Producer under services/stream. Read Stream, Automation target and shared screen-stream guides, inspect real producer/gateway/web/API code.
- Stream API owns session coordination and local Producer IPC; Gateway owns scoped session/viewer authorization. Automation resolves canonical live targets for new capture; Core owns public RBAC and status composition. Python Agent/Core do not relay video. Preserve view vs control permissions, session token scoping, bounded queues/backpressure, idle/cleanup, keyframes/reconnect, audio/control and independent viewer release.
- Only authorized USB and verified private LAN ADB are supported now. WAN presence is not WAN ADB or public streaming. Retain REMOTE_ADB_TRANSPORT_UNAVAILABLE until approved transport exists; never expose raw ADB, ingest/internal REST or producer IPC. Cloudflare ingress alone does not solve device transport.
- Reuse canonical identity and existing viewport/state across Nodes and Screen Streaming. One expanded node, stable viewer across polling/tabs, cleanup on collapse/unmount, actual resolution/capability; do not couple deployment eligibility to stream success.
- Run producer/gateway typecheck/build, shared contract and FE tests, mock plumbing where applicable, actual authorized USB/LAN regression and separate WAN tests only if scoped. A mock or browser build is not physical evidence. Record H-04 gates and blockers. Do not change the approved boundary/lifecycle or choose WAN transport without approved task.

## Runtime and transport checks

Use the nodejs route for Gateway/Producer runtime mechanics, ui-design for operator presentation, system-design/infrastructure/security for a separately approved service split or WAN design. Check per-viewer isolation, queue bounds, capture/decoder recovery and cleanup under a stalled/disconnected viewer; record actual frame latency and resource usage only when measured. Preserve the shared binary/control contract and test both USB and private LAN as applicable. Do not treat generic WebSocket or tunnel success as proof of scrcpy WAN.

For CE work, retain Master Producer, USB-only stream and per-capability verified transport. Tailscale-first WAN is approved as a target, not proof; the Stream Extension is setup-only, with no on-device Producer.

CE local agent verification excludes Playwright/browser execution. Write relevant browser regressions for post-merge CI, run local unit/regression and non-browser functional/build checks, and leave owner hardware acceptance separate.
