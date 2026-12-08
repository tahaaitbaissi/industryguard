# Design system files

Read [`../../DESIGN.md`](../../DESIGN.md) first. This folder implements it for the
IndustryGuard Control Plane.

| File | What it is |
|---|---|
| `tokens.css` | The only place raw color values are allowed. Semantic tokens by job. |
| `components.md` | shadcn-style primitives, table density, status encoding and drawers. |
| `patterns.md` | Shell, login, alert queue, mobile and resilience patterns. |
| `anti-slop.md` | Explicit ban list and visual review checklist. |

## Stack

- Tailwind CSS with semantic tokens mapped in `app/frontend/tailwind.config.js`.
- shadcn/ui-style primitives in `app/frontend/src/components/ui` (Radix under the hood).
- Lucide icons, 16 px, 1.5 px stroke.
- Plain React for feature composition.

## Rules

1. Use `var(--color-*)` / Tailwind semantic classes (`bg-surface`, `text-content-muted`,
   `border-line-subtle`, `text-status-critical`). Never a raw value in feature code.
2. Reuse `components/ui`. If a new primitive is required, add it there first.
3. Accent blue is reserved for primary state-mutating actions; status colors are the only
   other strong color.
4. `npm run lint:design` fails on raw colors, gradients, emoji and placeholder copy.
5. Review at 1440×900 and 390×844, including empty/loading/error states.
6. No Figma MCP is configured here; when a design file is supplied, map it to tokens and
   compare with Playwright screenshots. Do not paste Figma values into feature code.
