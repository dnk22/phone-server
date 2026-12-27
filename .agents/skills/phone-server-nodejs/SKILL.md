---
name: phone-server-nodejs
description: Implement or review Node.js/TypeScript runtime, WebSocket, async IO, binary streams, resource lifetime and process behavior in gateway/producer or separately approved Node services.
---
# Node.js runtime workflow

Use nodejs route and actual package.json/lockfile; keep current ESM/TypeScript, ws and esbuild conventions. Node-specific behavior lives here; stream session/ADB/media protocol belongs to streaming.

- Validate incoming JSON, binary lengths, protocol discriminators and configuration at runtime (TypeScript types are not input validation). Use typed errors and explicit async state transitions. Keep CPU-heavy, synchronous filesystem/process operations and unbounded parsing out of hot event-loop callbacks; measure before adding worker threads.
- Reuse connections/resources with explicit ownership. Propagate deadline/cancellation across awaited operations. Handle rejected promises, socket errors, close and aborted work; attach cleanup once, dispose timers/listeners/streams/child processes on all terminal paths. Do not treat process-wide uncaught failures as recoverable request errors.
- Design bounded memory and concurrency: honor stream write/drain backpressure; for ws inspect queue/buffer limits, max message size and slow consumer policy. Keep binary frames as binary, avoid redundant copies/encoding. Media drop/recovery must follow the shared stream contract (not arbitrary frame dropping). No unbounded per-session queues or busy-loop polling.
- Validate socket/message authentication and per-action authorization at boundaries (security skill). Implement heartbeat/deadline and reconnect policy appropriate to the existing protocol; don't treat socket-open as authorized/ready. Distinguish clean close from transport failure. Stop intake, cancel/drain within a deadline and close owned resources on approved shutdown.
- Preserve existing scripts and package manager; no new runtime framework or dependency without a concrete need and scoped approval when changing architecture. Use lockfile-resolved versions, don't install global tools.

## Acceptance

Run affected typecheck/build and focused tests using existing package scripts. Exercise malformed/oversize payload, failure, timeout, close/reconnect, concurrent sessions and slow consumer; check resource counts/queue sizes settle after cleanup. For media semantics follow streaming tests; Node build alone does not prove device/transport acceptance.
