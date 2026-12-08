# Page patterns

## Control-plane shell

- Fixed left rail: 220 px expanded, 56 px collapsed. Groups: Operations, Asset Registry,
  Analytics & MLOps, Reporting & Admin.
- Rail items use Lucide icons and labels; collapsed mode shows icons with `title`.
  Disabled modules stay visibly disabled; do not fake a page.
- Top context bar: 48 px; tenant badge, site/line scope filter, UTC clock and inference
  health. No duplicate filter bars inside cards.
- Main content uses 16 px card padding, 20 px section gap, max width 1600 px.
- Mobile: rail becomes an off-canvas menu; the top bar keeps tenant and inference state,
  and a single scope selector sits above the view. No duplicate filter bars inside cards.

## Login

- Centered 400 px surface card on canvas.
- Brand, `TENANT ACCESS` label, `Sign in` H1, one sentence, two fields, accent primary
  button.
- Demo account block with mono credentials and a copy button; gateway footnote.
- No hero, illustration, gradient or marketing headline.

## Fleet overview

1. Page heading and refresh.
2. Four metrics: open alerts, acknowledged, assets, work orders.
3. Alert queue panel (OPEN + ACKNOWLEDGED, newest first).
4. Sites and assets panels with `View all`.
5. Drawer opens on row click.

## Alert queue

- One page-level status filter: Active / Open / Acknowledged / Closed / All; show the exact
  filter query and row count.
- Table: Severity, Asset (code + site), Diagnosis, Triggered UTC, Status, Action.
- Acknowledge on OPEN; Close only on ACKNOWLEDGED. Close is disabled with the domain
  tooltip until acknowledged. Viewer role gets disabled actions.
- Row click opens the alert drawer; row action buttons stop propagation.

## Tables on phones

Below 1024 px, tables become labeled stacked rows: status badges, mono identifiers and
actions remain visible without horizontal clipping. Row density gives way to touch
targets; desktop keeps the 40 px table rows.

## Model registry

- Side-by-side version list with stage, SHA-256 checksum, metrics and registration time.
- ADMIN-only promotion to `PRODUCTION`; the previous production version is archived.
- Register a new STAGING version from a drawer; application version tags are immutable.

## Executive KPIs

- Tenant-wide operational summary: open/acknowledged/closed alerts, SLA breaches,
  acknowledgement rate, work orders, completed work orders, MTTR, measurements and assets.
- Values come from live service data; null metrics render as `—`, never a synthesized
  number.
- One page-level refresh, no per-card filters.

## States

- Loading: skeleton rows at the exact 40 px row height, no shimmer.
- Empty: title, one sentence, active filter query, `Reset filters` when relevant.
- Error: inline critical border, RFC 7807 detail, `Try again`.
- Inference degraded: non-blocking status badge in the top bar; ingestion stays active.

## Copy

Real domain language only: site, asset, sensor, measurement, alert, work order. Buttons are
verbs. No `John Doe`, `Acme Corp`, lorem ipsum or emoji as filler.
