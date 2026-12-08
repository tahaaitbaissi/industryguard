# Page patterns

## Login

- Canvas background, one 390 px white card, 32 px padding.
- Brand, 28 px gap, `Sign in` heading, one sentence of context.
- Two fields, primary `Sign in`, demo-account block separated by a 1 px rule, gateway
  footnote.
- No hero, illustration, marketing headline or split-screen gradient.

## Dashboard

- Left 224 px sidebar: brand, anchors to Overview / Open alerts / Sites / Assets, user at
  the bottom, ghost sign-out.
- Top bar: section context and tenant ID; on mobile, brand + sign-out.
- Main: title + one sentence + Refresh; metrics strip; full-width alert queue; two-column
  sites/assets grid.
- Alerts come before inventory because incidents are the operator's first job.

## Tables on phones

- Below 640 px, hide the table header and render each row as a labeled stack.
- Each `td` has `data-label`; labels are 9 px uppercase muted.
- The first cell is the row title (`.cell-strong` + `.cell-sub`).
- Never leave a horizontally clipped table; use the stack.

## Loading, empty and error

- Loading: one line with spinner; no skeleton shimmer.
- Empty: plain title + sentence; no illustration.
- Error: message + `Try again`; preserve the section frame.
- All-clear alerts: `state-positive`, not a celebratory illustration.

## Copy

- Use real domain language: site, asset, sensor, measurement, alert, work order.
- Dates are localized; IDs are shortened with an ellipsis and available in `title`.
- Do not write “John Doe”, “Acme Corp”, “Lorem ipsum” or emoji as filler.
- Buttons are verbs: `Sign in`, `Refresh`, `Create site`, `Acknowledge`.
