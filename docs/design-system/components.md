# Components

The local component library is `app/frontend/src/components/ui`, built shadcn-style on
Radix primitives. Feature code composes these; it does not invent buttons, inputs, badges,
tables or drawers.

## Buttons

`Button` variants: `primary`, `secondary`, `ghost`, `outline`, `destructive`.
Sizes: `default` (36 px), `sm` (32 px), `icon`, `icon-sm`.

- `primary` uses accent blue and is reserved for state-mutating CTAs: Acknowledge, Create
  site, Complete work order, model promotion.
- `secondary` is the default table/action button.
- `ghost` is for navigation and icon actions.
- Disabled destructive actions carry a `title` explaining the rule (for example
  `Must be acknowledged before closing`).
- No shadows, gradients or per-page colors.

## Inputs

`Input` is 36 px high, white (`surface`) background, 1 px strong border, accent focus ring.
Always pair with a visible `<label>`; placeholder is not a label.

## StatusBadge

Every domain state is a plain sentence-case text label in a muted semantic tone. No dot,
pill, border, background fill or icon. The word itself carries the state.

- healthy: `HEALTHY`, `ACTIVE`, `PRODUCTION`, `DONE`
- warning: `WARNING`, `ACKNOWLEDGED`, `STAGING`, `PENDING`, `IN_PROGRESS`
- critical: `CRITICAL`, `OPEN`, `FAILED`
- degraded: `PENDING_ANALYSIS`, `DEGRADED`
- neutral: `CLOSED`, `ARCHIVED`, `DRAFT`, unknown

## Tables

- `Table` primitives from `components/ui/table`; row height is 40 px.
- Header is 12 px medium sans, sentence case, muted; no zebra striping, no pills.
- Dense four- to seven-column layouts; use truncation, not wrapping, for messages.
- Row actions stop propagation so opening the detail drawer is separate from acting.
- Numeric and timestamp cells use tabular numerals in the sans font
  (`YYYY-MM-DD HH:mm:ss UTC`); monospace is reserved for identifiers and codes.

## Panel

`Panel` + `PanelHeader` + `PanelBody`: 1 px border, surface background, 8 px radius, no
shadow. Header: 14 px title, optional muted count, optional action.

## Sheet

`Sheet` is the right-hand inspection drawer (480–640 px). Use it for alert, asset and work
order detail. It preserves the table behind it and has a close control. Title and
description are required for accessibility.

## CopyButton

Identifiers and asset codes render in mono with a one-click copy control. Feedback is a
check icon for 1.2 s; no toast.

## Icons

Lucide only, 16 px default, 1.5 px stroke. No emoji, no decorative illustrations.
