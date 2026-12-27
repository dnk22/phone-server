---
name: phone-server-web
description: Develop or review React/Vite/TanStack dashboard, authenticated navigation, Core API integration, Nodes/Screen Streaming UI, Multimedia and browser regression.
---
# Web workflow

- Follow harness and graph web route, plus affected API/service domain. Inspect packageManager/lock, routes and existing feature-level APIs/hooks/types/components. Use shared CMS theme/UI, TanStack Router/Query/Table, and existing validation conventions rather than new libraries.
- Respect cookie auth/refresh and permission-aware catalog/navigation; no token localStorage or direct raw Agent/DB access. Server owns authorization. Missing optional capabilities need honest unavailable/error states; no invented data, fake progress or success.
- For Infrastructure/Nodes use DA-13–15 spec and HTML reference as design input, not copied scripts/mocks. Preserve Online/Offline primary presentation, independent Agent state, actual source/unknown values, single expanded stream with stable lifecycle, Services SSH action and bounded Logs. Deployment dialog reflects durable jobs, gate rechecks, fixed phases and safe cancellation; closing UI does not restart job.
- Verify build/typecheck, lint, changed-file format, relevant browser/contract tests, responsive/accessible behavior and loading/error/permission/stream regression. Test real login and touched flows where available. Report blocked browser/device gates through H-04.
