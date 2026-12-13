---
name: phone-server-web
description: Implement or review Phone Server React/Vite dashboard features, TanStack routes/query, forms, tables, authentication, RBAC and Infrastructure UI.
---
# Frontend workflow
- Inspect web/package.json, lockfiles, routes, feature modules, shared UI and API client. Follow existing React/TypeScript, TanStack Router/Query/Table, Tailwind/Radix, react-hook-form/Zod and Zustand patterns. Reuse shared components; don't introduce another UI system or state library.
- Keep feature-level API/query keys/types/components/hooks/schemas organized consistently. Use backend contracts and generated OpenAPI; no hardcoded data when actual endpoints exist, no direct Agent or database calls.
- Preserve credentialed cookie auth and existing refresh behavior; do not put access/refresh tokens into localStorage. Respect RBAC, catalog/navigation and server authorization; UI gating alone is not security.
- Infrastructure views share device identity with Automation. Clearly distinguish online/offline/stale/unknown and core service status; show last seen, permitted actions, loading/skeleton, empty/error/retry and command failure states. Poll Master initially; avoid extra realtime infrastructure.
- Check responsiveness, keyboard/accessibility, overflow and layout stability. Reuse existing theme and UX conventions.
- Run scripts from web/package.json with the actual package manager: build (tsc -b + Vite), lint, format:check and focused browser tests when relevant. Use existing Playwright/Vitest setup, not a new framework. Check real login and touched flows when Master is available; report blocked browser checks.
