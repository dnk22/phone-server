---
name: phone-server-web
description: Develop or review React/Vite/TanStack dashboard, authenticated navigation, Core API integration, Nodes/Screen Streaming UI, Multimedia and browser regression.
---
# Web workflow

- Follow harness and graph web route, plus affected API/service domain. Inspect packageManager/lock, routes and existing feature-level APIs/hooks/types/components. Use shared CMS theme/UI, TanStack Router/Query/Table, and existing validation conventions rather than new libraries.
- Respect cookie auth/refresh and permission-aware catalog/navigation; no token localStorage or direct raw Agent/DB access. Server owns authorization. Missing optional capabilities need honest unavailable/error states; no invented data, fake progress or success.
- For Infrastructure/Nodes use DA-13–15 spec and HTML reference as design input, not copied scripts/mocks. Preserve Online/Offline primary presentation, independent Agent state, actual source/unknown values, single expanded stream with stable lifecycle, Services SSH action and bounded Logs. Deployment dialog reflects durable jobs, gate rechecks, fixed phases and safe cancellation; closing UI does not restart job.
- Verify build/typecheck, lint, changed-file format, relevant browser/contract tests, responsive/accessible behavior and loading/error/permission/stream regression. Test real login and touched flows where available. Report blocked browser/device gates through H-04.

## React / TypeScript checklist

- Keep server data in TanStack Query, URL state in Router and local interaction state local; use existing Zustand stores only for shared client state. Derive display values during render; use effects for external synchronization with cleanup, not mirroring props/queries. Keep node/viewer identity stable across refetches.
- Key queries by all relevant parameters and effective scope; prevent cross-session cached data reuse at logout/identity change. Choose freshness/refetch and retry by domain (live presence vs catalog), avoid stacked intervals, cancel stale requests and invalidate affected keys after mutation. Never retry a non-idempotent device action blindly.
- Fetch independent resources concurrently when allowed; avoid request waterfalls or unnecessary global subscriptions. Preserve typed API boundaries and runtime validation for untrusted data. Do not hand-edit generated route tree; use existing scripts. Lazy-load expensive features only where the existing route pattern supports it; profile renders/bundles before optimization.
- Use existing pnpm scripts, Vitest browser and Playwright setup. Cover state transitions, permission denial and stale/failed responses, not just snapshots. Use ui-design route for layout or interaction changes; no Next.js/RSC/SSR patterns in this Vite SPA.

For the CE program, follow the task in execution: do not install/run Playwright or Vitest browser locally. Add browser regressions for PR and post-merge CI; use Node-only unit/regression checks and build/typecheck locally. Record results against the exact PR candidate or integrated commit separately; CI_PENDING is not PASS.
