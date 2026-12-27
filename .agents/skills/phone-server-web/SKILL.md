---
name: phone-server-web
description: Implement or review Phone Server React/Vite dashboard features, TanStack routes/query, forms, tables, authentication, RBAC and Infrastructure UI.
---
# Frontend workflow
- Inspect web/package.json, lockfiles, routes, feature modules, shared UI and API client. Follow existing React/TypeScript, TanStack Router/Query/Table, Tailwind/Radix, react-hook-form/Zod and Zustand patterns. Reuse shared components; don't introduce another UI system or state library.
- Keep feature-level API/query keys/types/components/hooks/schemas organized consistently. Use backend contracts and generated OpenAPI; no hardcoded data when actual endpoints exist, no direct Agent or database calls.
- Preserve credentialed cookie auth and existing refresh behavior; do not put access/refresh tokens into localStorage. Respect RBAC, catalog/navigation and server authorization; UI gating alone is not security.
- Infrastructure views share device identity with internal Automation. Primary UI status is Online/Offline; stale/unknown/revoked remain internal diagnostics, separate from Agent installation/connectivity and service status; show last seen, permitted actions, loading/skeleton, empty/error/retry and command failure states. Poll Master initially; avoid extra realtime infrastructure.
- Check responsiveness, keyboard/accessibility, overflow and layout stability. Reuse existing theme and UX conventions.
- Run scripts from web/package.json with the actual package manager: build (tsc -b + Vite), lint, format:check and focused browser tests when relevant. Use existing Playwright/Vitest setup, not a new framework. Check real login and touched flows when Master is available; report blocked browser checks.

## DA-13–DA-15 UI
Use approved Nodes HTML reference for compact row + expanded left stream/right tabs and deployment dialog. Preserve shared CMS theme, no copied CDN/mock script, no hardcoded values, native selects or fake success. Reuse streaming components/session lifecycle; only one expanded Nodes device, tab/poll changes do not restart viewer. Move existing Devices grid to Infrastructure Screen Streaming; The external-editor workflow pages have since been retired; preserve other Automation functionality. Restart SSH only Services, log Select/Read only Logs. Full Deploy modal four groups, real durable job state/logs, amber manual action with explicit Continue/recheck, green verified success, fixed-height terminal and safe retry/cancel. Closing/reopening modal never restarts or cancels job. Verify permission gates, responsive stacking, accessible controls, stable loading/error states and real browser acceptance.
