# Components

All components are plain React + CSS. There is no UI framework; primitives are shared
classes, not per-page inventions. This is the local component library: use it first. For
overlays, menus, dialogs, popovers or toasts, use Radix UI / shadcn primitives rather than
hand-rolling; add a design-system note before introducing a dependency.

## Buttons

```tsx
<button className="btn btn-primary">Sign in</button>
<button className="btn btn-secondary btn-small">Acknowledge</button>
<button className="btn btn-ghost btn-block">Sign out</button>
```

- `.btn` is the base: 36 px, 500 weight, 6 px radius, 120 ms color transition.
- `.btn-primary` is near-black. There is one primary action per view.
- `.btn-secondary` is white with a border.
- `.btn-ghost` is for low-emphasis navigation/utility actions.
- `.btn-small` is 30 px; `.btn-block` fills its container.
- Never use an inline color, shadow or gradient on a button.

## Inputs

```tsx
<div className="field">
  <label htmlFor="site-name">Site name</label>
  <input id="site-name" className="input" />
</div>
```

- Always pair a label with an input; placeholder is not a label.
- Focus is a black border + 3 px soft ring. Do not recolor per page.
- Validation messages use `.form-message` plus `.form-error` or `.form-success`.

## Panels

```tsx
<section className="panel" aria-labelledby="sites-heading">
  <header className="panel-header">
    <div>
      <h2 id="sites-heading">Sites</h2>
      <p>Physical locations in your tenant.</p>
    </div>
    <span className="count-badge">4</span>
  </header>
  <div className="panel-body">…</div>
</section>
```

- One border, 8 px radius, white surface, no shadow.
- Header: 13 px title, 11 px muted description, muted count.
- Do not nest cards inside cards unless the inner element is a form or empty/error state.

## Metrics

- Three cells in one bordered strip. Label is 10 px uppercase muted; value is 26 px
  tabular. No icons, sparklines or colored tiles.

## Tables

- `.table-wrap` + `.data-table`. Header is muted and uppercase; rows use 1 px dividers;
  hover is a surface change only.
- Every body cell carries `data-label` so the mobile stack can label it.
- Primary cell: `.cell-strong`; secondary line: `.cell-sub`; IDs use `.inline-code`.
- Status is a dot + text (`.status-pill`), not a filled pill.
- Criticality is a rectangular `.badge` (4 px radius) with a severity tone class.

## Alerts

- `.alert-list` of `.alert-card` rows.
- A 3 px left bar carries severity; the `.badge` and timestamp sit on the top line.
- Message is 12 px primary text; metadata is 10 px muted.
- Action is `.btn-secondary.btn-small`; no shadow or lift on hover.

## Feedback and state

- Banners: `.banner-info`, `.banner-error`, `.banner-success`.
- Loading: `.state-loading` with the single spinner.
- Error: `.state-error` with message and a retry button.
- Empty: `.state-empty` (`.state-positive` for all-clear).
- No illustrations, emoji or decorative marks.

## Navigation

- Sidebar `.nav-link`; active is `.is-active` with a selected surface, not an accent bar.
- Counts use `.nav-count`; no notification bubbles or badges with gradients.
- Mobile uses the top bar with brand and sign-out; the sidebar is hidden below 880 px.
