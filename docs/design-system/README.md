# Design system files

Read [`../../DESIGN.md`](../../DESIGN.md) first. This folder implements it.

| File | What it is |
|---|---|
| `tokens.css` | The only place raw color values are allowed. Semantic tokens by job. |
| `components.md` | Markup and class rules for buttons, inputs, panels, tables, alerts and status. |
| `patterns.md` | Page-level recipes: login, dashboard, mobile tables, state views. |
| `anti-slop.md` | Explicit ban list and visual review checklist. |

## Rules

1. Use `var(--color-*)`, `var(--font-*)`, `var(--radius-*)` and the spacing scale. Do not
   introduce a new color for a one-off component.
2. Reuse an existing primitive before creating a component. If a new primitive is truly
   needed, add it here first, then use it.
3. `app/frontend/src` may not contain hex/rgb/hsl values, gradients, emoji or placeholder
   copy. `npm run lint:design` enforces this.
4. `npm run build` includes the design lint. A raw color is a build failure, not a review
   comment.
5. Review the rendered UI at 1440×900 and 390×844, including loading, empty and error
   states.

The token file is imported by `app/frontend/src/styles.css`. Do not copy values into
feature CSS; add a semantic token instead.

## Figma MCP and visual review

No Figma MCP server is configured in this workspace. When the owner supplies a Figma
file or MCP connection, read it before writing UI code, map its decisions to semantic
tokens here, and compare the rendered page with Playwright screenshots at 1440×900 and
390×844. Do not import Figma values directly into feature code.
