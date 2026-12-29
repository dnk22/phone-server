---
name: phone-server-system-design
description: Design or review service boundaries, deployment profiles, distributed contracts, availability, data ownership, concurrency and architecture decisions for Phone Server.
---
# System design workflow

Follow H-01–H-06 and the system-design graph route. Start from the current and target project architecture, not a generic cloud template.

## Design before changing a boundary

- State operator use case, deployment profile, actual current dependencies, expected load and environment. Mark unknown scale, latency, capacity and OS support as assumptions; do not invent SLOs. Draw the request/data/control paths and trust boundaries. List the data owner, callers, lifetime, protocol and compatibility for every changed interface.
- One logical Core authority; keep durable identity/jobs separate from live presence and media transport. Optional services have explicit configuration, readiness and failure behavior. Reuse current storage and process model. Do not introduce brokers, per-service databases, service discovery, containers, HA or a new WAN transport merely because a pattern recommends them.
- Examine timeout/disconnect, restart, duplicate or reordered events, stale status, slow consumer, cancellation, partial completion and exhausted resource scenarios. Define bounded queues, concurrency, deadlines and recovery. Retry only classified transient failures within a shared budget, with backoff/jitter; mutating operations require proven idempotency or reconciliation, not automatic replay.
- Isolate failure and resource contention between Core, optional services and media sessions. Consider a circuit breaker or separate resource pool only where repeated faults justify complexity. Design compatibility across upgrade/rollback and show how an absent optional service degrades without losing Core access.
- Before implementation of a changed boundary, record alternatives (including no change), tradeoffs, evidence, risks, compatibility, migration/rollback and owner decision in the existing project authority/domain spec or a scoped decision record linked from the graph. A proposal is not execution authorization.

## Acceptance

Specify which deployment profiles and failure cases will be tested, how each state is observed, and which needs authorized hardware or WAN. Measure representative latency/resource budget if performance is a goal; reject unverified claims about scale. Review contract/consumer and security impact through the security route. Follow H-04 before asserting feasibility.

For CE work, the approved connectivity/extension contract defines target ownership and phase dependencies. Keep current runtime descriptions separate from target decisions; no local Producer or mandatory provider/plugin runtime.
