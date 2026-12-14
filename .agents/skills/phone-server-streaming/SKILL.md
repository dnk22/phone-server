---
name: phone-server-streaming
description: Work on or regress Phone Server ADB device discovery, scrcpy stream producer, gateway, shared screen-stream contract and browser WebCodecs viewer.
---
# Streaming workflow
Read backend-master/services/automation/README.md and shared/contracts/screen-stream/README.md, then inspect actual source. V2 docs supersede legacy identity/presence only where requested.
- Master owns scrcpy/ADB and producer sessions; Python and Agent do not relay video. Gateway owns scoped ingest/viewer authorization, relay, backpressure, idle cleanup and control. Producer IPC remains local Unix socket. Keep shared TypeScript protocol consistent across producer/gateway/web.
- USB and private LAN ADB supported when provisioned; validate reachable private endpoints. WAN presence is not WAN ADB: preserve REMOTE_ADB_TRANSPORT_UNAVAILABLE until approved secure overlay. Never expose raw ADB, producer IPC, ingest or internal Gateway routes publicly. Do not weaken address checks to accommodate non-RFC1918 LAN.
- Preserve permission checks (view vs control), scoped session tokens, lifecycle cleanup, reconnect/keyframe behavior and audio/control functionality. Bound queues and avoid logging tokens/media payloads.
- Run existing gateway/producer typecheck/build and relevant web tests; make automation-run with mock adapter can test plumbing but not real ADB/scrcpy. Where actual device access exists, verify USB/LAN streaming, late viewer/keyframe, controls, audio and cleanup as relevant. Mark untested physical paths honestly.

## DA-13 integration
Existing Automation Devices grid moves to Infrastructure Screen Streaming, with the same viewer/controls reused in expanded Nodes. One Nodes expansion; preserve viewer across tabs and polling, release only its own viewer/session on collapse/unmount. Stream metadata from actual device/producer, no fake model resolutions/actions. USB-only before enrollment must stream when authorized. Deployment may use independently authorized stream for user assistance but is not contingent on stream success. Never bypass Android permission prompts. Keep separate view/control/deploy permissions, existing transport restrictions and stream regression gates.
