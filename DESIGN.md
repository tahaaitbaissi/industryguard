# IndustryGuard design system

> **Status:** provisional. This file defines the current shipped UI. If the project owner
> supplies a final `DESIGN.md`, that file replaces this one and becomes the single source
> of truth. Do not keep two competing versions.

## Aesthetic direction

**An instrument panel, not a marketing page.** IndustryGuard is used by reliability
engineers during a shift: the screen should be quiet, dense and predictable. Information
hierarchy does the work; color is reserved for state. Nothing floats, glows or competes
with the data.

Three adjectives: **industrial, plain-spoken, precise.**

## Principles

1. **Information first.** Every element either carries data or performs an action.
2. **Neutral by default.** Black, white and warm gray. Severity is the only strong color.
3. **Flat surfaces.** Borders and spacing create structure. No gradients, glass, glow or
   decorative shadows.
4. **One accent.** Primary actions are near-black; there is no brand orange.
5. **Real content.** Domain language only. No lorem ipsum, "John Doe", "Acme Corp" or
   emoji used as decoration.
6. **Restrained motion.** State changes only. No entrance animations, parallax or hover
   lifts.

## Palette

Raw values live only in [`docs/design-system/tokens.css`](docs/design-system/tokens.css).
Feature code uses the semantic token names.

| Token | Value | Job |
|---|---|---|
| `--color-canvas` | `#f5f5f2` | page background |
| `--color-surface` | `#ffffff` | cards, panels, inputs |
| `--color-surface-subtle` | `#fafaf7` | table headers, inset forms |
| `--color-sidebar` | `#fbfbf8` | navigation rail |
| `--color-text-primary` | `#171717` | headings, values |
| `--color-text-secondary` | `#52524c` | body copy |
| `--color-text-muted` | `#8a8a82` | labels, metadata |
| `--color-border` | `#e4e4de` | default divider |
| `--color-border-strong` | `#d2d2ca` | input and button borders |
| `--color-action` | `#1c1c1c` | primary button |
| `--color-danger` | `#b42318` | destructive state |
| `--color-warning` | `#b54708` | medium severity |
| `--color-success` | `#067647` | active / all clear |
| `--color-info` | `#175cd3` | informational state |

Severity has four token groups (`low`, `medium`, `high`, `critical`) each with `text`,
`surface`, `border` and `accent`. Use the group, never a raw hue.

## Typography

- Family: `--font-body` (Inter when available, then the system UI stack).
- Code and IDs: `--font-code`.
- Body: 14 px / 1.5.
- Page title: 24 px, 600, tracking −0.025em.
- Panel title: 13 px, 600.
- Table header / metric label: 10 px, 600, uppercase, tracking 0.06em.
- Table body: 12 px.
- Metadata: 10–11 px, muted.
- Numbers use `font-variant-numeric: tabular-nums`.

## Layout and spacing

- 4 px base scale, tokens `--space-1` to `--space-7`.
- App shell: 224 px sidebar + fluid content, max content width 1160 px.
- Panel radius `--radius-panel` (8 px); controls `--radius-control` (6 px); badges
  `--radius-badge` (4 px).
- Desktop: metrics strip, full-width alert queue, then a two-column sites/assets grid.
- Below 880 px: sidebar becomes a top bar; below 640 px: metrics and tables stack.

## Component patterns

- **Library:** the shared primitives below are the local component library. Complex
  overlays/menus use Radix UI or shadcn primitives; do not hand-roll them or add a
  dependency without a design-system note.
- **Button:** 36 px high, 6 px radius, 13 px/500. Primary near-black; secondary white with
  a border; ghost text-only. No shadows.
- **Input:** 38 px high, 1 px border, focus is a black border plus a 3 px soft ring.
- **Panel:** white surface, 1 px border, 8 px radius. Header has title, one-line
  description and a muted count.
- **Metric:** label above a 26 px tabular value; three cells in one bordered strip.
- **Table:** 1 px outer border, muted header row, 1 px row dividers, no zebra striping.
  On phones each row becomes a labeled stack.
- **Alert row:** 3 px severity bar on the left, severity badge, timestamp, message, asset
  reference and a secondary Acknowledge button. No card shadow.
- **Status:** 5 px dot + text. Active is green; inactive is muted.
- **Login:** one 390 px card on the canvas. Wordmark, heading, two fields, primary button,
  demo-account block. No hero or illustration.

Detailed class and markup rules: [`docs/design-system/components.md`](docs/design-system/components.md).
Page recipes: [`docs/design-system/patterns.md`](docs/design-system/patterns.md).

## Motion

- Only the loading spinner animates.
- Hover, focus and active states are 120 ms color/border transitions.
- No entrance animations, transforms, parallax, skeleton shimmer or animated gradients.

## Ban list

- Purple/blue gradients; any gradient as decoration.
- Floating glass cards, glow, neon, blurred blobs.
- Card-inside-card nesting without a structural reason.
- Excessive pills; badges are rectangular with a 4 px radius.
- Emoji as UI or decoration; decorative check marks.
- Placeholder names (`John Doe`, `Acme Corp`) and lorem ipsum.
- Raw hex/rgb/hsl colors in `app/frontend/src` outside the token file.
- More than one accent color for actions.

See [`docs/design-system/anti-slop.md`](docs/design-system/anti-slop.md) for the review
checklist.

## Enforcement

- `cd app/frontend && npm run lint:design` fails on raw colors, gradients, emoji and
  placeholder copy in `src/`.
- `npm run build` runs the design lint before TypeScript and Vite.
- UI work must be reviewed in a browser at **1440×900** and **390×844**, including empty,
  error and loading states.
- `` and `` point every agent at this file and
  [`docs/design-system/`](docs/design-system/).
