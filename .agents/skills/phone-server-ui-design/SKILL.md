---
name: phone-server-ui-design
description: Design or visually review operator dashboard screens, shadcn/Radix components, Tailwind tokens, accessibility, responsive layout and real operational status/action UX.
---
# Operator UI design workflow

Use the ui-design route alongside web; read the approved domain spec and existing screens before styling. This is an operations console, not a marketing landing page.

- Identify operator task, information priority, decision and next action. Start with the existing dashboard shell, shared theme tokens, shadcn/Radix primitives, icons, typography, spacing and data-table patterns in web/src. Reuse them; don't import an external design system, overwrite customized primitives or change global styles for a local feature. Favor scannable aligned data and compact consistent controls over decorative badges, cards and redundant text.
- Sketch layout and state matrix first: loaded, empty, loading, stale/unknown, offline, forbidden, absent capability, error and success. Preserve independent status semantics from the domain contract. Show actual values/units, timestamp/source where relevant, action availability/reason and safe recovery. Never make offline equal unknown or display simulated progress.
- Keep primary actions clear and destructive actions explicit with impact/target confirmation. Forms have labels, contextual validation and persistent error feedback; prevent duplicate submissions without losing inputs. Async operation feedback must reflect durable server state, not a transient optimistic guess. Keep dialogs focused and return focus on close.
- Prefer native controls and semantic headings/table/navigation. Provide accessible names for icon controls, visible unobscured keyboard focus, keyboard navigation, meaningful status announcements and readable contrast; never rely only on color. Maintain usable hit areas (aim for at least 24 × 24 CSS pixels, accounting for WCAG 2.2 AA target-size exceptions and larger touch controls where space permits), zoom/reflow, localization/long labels and reduced-motion preference. Use existing dark/light tokens and preserve RTL behavior.
- At narrow widths adapt table/actions without clipping important data; deliberate horizontal scroll is acceptable for dense tables when accessible. Avoid layout jumps on polling and stream aspect changes. Don't change approved copy/layout outside scope.

## Acceptance

Inspect the actual browser at representative desktop and narrow widths, both themes if affected, keyboard-only operation, long/empty/error data, dialog focus and status changes. Compare screenshots with the approved project reference where applicable; verify alignment, overflow, spacing, contrast and interaction. Report not-run visual gates honestly; lint/build cannot establish visual quality or WCAG conformance.
