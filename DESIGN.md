---
name: IndustryGuard Control Plane Design System
platform: Web (React + TypeScript + Tailwind CSS + shadcn/ui)
colors:
  bg-canvas: "#F8F9FB"
  bg-surface: "#FFFFFF"
  bg-surface-elevated: "#F3F4F6"
  border-subtle: "#E5E7EB"
  border-strong: "#D1D5DB"
  text-primary: "#111827"
  text-secondary: "#4B5563"
  text-muted: "#6B7280"
  accent-primary: "#2563EB"
  accent-primary-hover: "#1D4ED8"
  status-healthy: "#15803D"
  status-warning: "#B45309"
  status-critical: "#B91C1C"
  status-degraded: "#6D28D9"
  status-neutral: "#4B5563"
typography:
  sans:
    fontFamily: "Inter, system-ui, sans-serif"
    h1: { fontSize: "24px", fontWeight: "600", lineHeight: "32px", letterSpacing: "-0.02em" }
    h2: { fontSize: "18px", fontWeight: "600", lineHeight: "26px", letterSpacing: "-0.01em" }
    h3: { fontSize: "14px", fontWeight: "600", lineHeight: "20px", letterSpacing: "0em" }
    body: { fontSize: "14px", fontWeight: "400", lineHeight: "20px" }
    label: { fontSize: "12px", fontWeight: "500", lineHeight: "16px", letterSpacing: "0.02em" }
  mono:
    fontFamily: "ui-monospace, SF Mono, Menlo, monospace"
    metric: { fontSize: "20px", fontWeight: "600", lineHeight: "28px", fontVariantNumeric: "tabular-nums" }
    code: { fontSize: "12px", fontWeight: "400", lineHeight: "18px", fontVariantNumeric: "tabular-nums" }
spacing:
  baseUnit: "4px"
  cardPadding: "16px"
  sectionGap: "20px"
  tableRowHeight: "40px"
rounded:
  none: "0px"
  sm: "4px"
  md: "6px"
  lg: "8px"
elevation:
  flat: "none"
  borderOnly: "1px solid {colors.border-subtle}"
  popover: "0 8px 24px rgba(17, 24, 39, 0.12)"
---

## 1. Overview & Aesthetic Direction

IndustryGuard is a high-reliability industrial predictive maintenance platform. The
interface is a **light, flat, everyday admin UI**: white surfaces on a very light gray
canvas, 1px borders instead of shadows, sentence-case labels in a plain sans font, and
status shown as a small colored dot plus a text label. Nothing decorative: no dark
telemetry chrome, no gradients, no glow, no pill badges. Every element exists to help
operators, reliability engineers, technicians, and data scientists diagnose equipment
health (`Site > ProductionLine > Asset > Component > Sensor`) without visual fatigue.

## 2. Color Roles & Semantic Constraints

- **Canvas & Surfaces:** Use `{colors.bg-canvas}` for the global viewport and
  `{colors.bg-surface}` for cards, sidebars, and data tables. Separate panels using
  `1px solid {colors.border-subtle}` rather than drop shadows.
- **Primary Action:** Reserve `{colors.accent-primary}` strictly for primary
  state-mutating CTAs (`Acknowledge Alert`, `Promote to Production`, `Create Work Order`,
  `Activate Asset`). Never use it for decorative banners or chart fills.
- **Domain State Encoding (Never Color-Only):** Every status pairs a small semantic color
  dot with an explicit sentence-case text label — no pill, border, background fill or icon:
  - `HEALTHY` / `ACTIVE` / `PRODUCTION`: `{colors.status-healthy}`
  - `WARNING` / `ACKNOWLEDGED` / `STAGING` / `PENDING`: `{colors.status-warning}`
  - `CRITICAL` / `OPEN` / `DRIFT_DETECTED` / `FAILED`: `{colors.status-critical}`
  - `PENDING_ANALYSIS` (Circuit Breaker Open / Inference Degraded):
    `{colors.status-degraded}`
  - `CLOSED` / `ARCHIVED` / `DRAFT`: `{colors.status-neutral}`

## 3. Typography & Telemetry Formatting

- **Tabular Numerals:** Sensor sampling rates (`12,000 Hz`), prediction confidence scores
  (`0.93`), latencies (`p99 142 ms`), MTBF/MTTR hours, and timestamps (always UTC
  ISO-8601, e.g., `2026-12-06 10:15:02 UTC`) render in the sans font with `tabular-nums`.
  Section labels, table headers and eyebrow text are sentence case — never uppercase,
  never letterspaced, never monospace.
- **Asset & Entity Identifiers:** Truncated UUIDs (`7f3a...`), asset codes
  (`PUMP-L2-04`) and checksums are the only text set in `{typography.mono}`, with a
  one-click copy button where useful.

## 4. Layout & Navigation Architecture

- **Shell:** Fixed left navigation rail (`220px`, collapsible to `56px`) grouped by bounded
  context:
  1. *Operations:* Live Fleet Overview, Alerts Queue (`OPEN` / `ACKNOWLEDGED`), Work Orders
  2. *Asset Registry:* Sites & Production Lines Hierarchy, Sensors & DataSources, Asset
     Onboarding Wizard
  3. *Analytics & MLOps:* Model Registry (`STAGING` vs `PRODUCTION`), Drift Reports (PSI),
     Feature Sets
  4. *Reporting & Admin:* KPIs (MTBF, MTTR, Availability, False Positive Rate), Scheduled
     Exports, Tenants & RBAC
- **Top Context Bar (`48px`):** Displays active `Tenant` badge, global `Site / Line` scope
  filter, UTC system clock, and an explicit health indicator for the inference pipeline
  (`Inference: Nominal` vs `Degraded — Buffering`).
- **Detail Inspection:** Clicking an Alert, Asset, Work Order, or Model Version opens a
  right-hand slide-over drawer (`480px`–`640px`) preserving table scroll position and
  filter state.

## 5. Core Domain Components

- **Alert Triage Table (`alert-service`):**
  - Compact `40px` row height. Columns: Severity, Asset (`Code + Line`), Predicted Fault
    Class (`OUTER_RACE`, `INNER_RACE`), Confidence (`%`), Confirmations (`3/3`), SLA Timer,
    Status, Primary Action.
  - Enforce domain state machine in UI: `Close Alert` action is disabled with tooltip
    `"Must be acknowledged before closing"` (HTTP 422 rule) until status is
    `ACKNOWLEDGED`.
- **Technician Feedback Form (`maintenance-service`):**
  - Required to close a `WorkOrder`. Structured radio group for `Verdict` (`CONFIRMED` vs
    `FALSE_POSITIVE`), searchable `Root Cause` selector, `Confirmed Label`, and
    `SparePart` SKU/quantity rows.
- **Model Promotion Gate (`model-registry-service`):**
  - Side-by-side metric comparison table (`STAGING` candidate vs current `PRODUCTION`
    version), SHA-256 artifact checksum verification badge, and explicit confirmation
    modal for `PLATFORM_ADMIN` promotion.
- **Asset Onboarding Stepper (`asset-service` + `ingestion-service`):**
  - 4-step linear wizard (`1. Site & Line` → `2. Asset & Components` → `3. Sensors &
    Bindings` → `4. Test Measurement Validation`). Step 4 displays live `202 Accepted` /
    `400 Rejected` payload feedback before enabling `Activate Asset`.

## 6. Interaction States & Resilience UX

- **Graceful Degradation Banner:** When `inference-service` circuit breaker is open,
  display a non-blocking top banner (`{colors.status-degraded}`) stating: *"Telemetry
  ingestion active. ML inference delayed — predictions queued for automatic replay."*
- **Empty & Error States:** Never render blank panels. Empty queues show the exact active
  filter query and a `Reset Filters` button. API errors parse RFC 7807
  `application/problem+json` (`title`, `detail`, `instance`) into actionable inline
  alerts.

## 7. Strict Anti-Slop Do's & Don'ts

- **DO** use crisp 1px borders, high-density tables, and monochromatic neutral surfaces so
  red/amber fault states immediately command attention.
- **DO** implement full keyboard focus rings (`2px solid {colors.accent-primary}`), loading
  skeletons matching exact table row heights, and disabled states for unauthorized RBAC
  roles (`VIEWER` vs `OPERATOR`).
- **DON'T** use any CSS gradients (`linear-gradient`, `radial-gradient`), glassmorphism
  (`backdrop-blur`), neon glows, or decorative background illustrations.
- **DON'T** use emojis anywhere in navigation labels, status badges, table headers, or
  empty states—use Lucide icons (`16px`, `1.5px` stroke) exclusively.
- **DON'T** duplicate date pickers or filter bars inside individual KPI cards; use one
  unified page-level filter bar.

## 8. Implementation Contract

- Tokens: `docs/design-system/tokens.css`, exposed to Tailwind through semantic names.
- Components: shadcn/ui primitives in `app/frontend/src/components/ui`, composed in
  feature components. Do not invent one-off buttons, inputs, badges or tables.
- Enforcement: `cd app/frontend && npm run lint:design && npm run build`. Raw colors,
  gradients, emoji and placeholder copy fail the build.
- Review: rendered pages at 1440×900 and 390×844, including empty, loading and error
  states. `npm run dev` on port 5173.
