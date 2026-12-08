# IndustryGuard operator console

React 18 + TypeScript + Vite frontend for the IndustryGuard platform. It talks only to the
Spring Cloud Gateway and covers the first console milestone:

- email/password sign-in against `POST /api/v1/auth/login`;
- the signed-in profile from `GET /api/v1/auth/me`;
- fleet metrics and an alert triage table with severity, fault class, confidence, SLA,
  status and a detail drawer;
- tenant-scoped sites from `GET /api/v1/sites`, plus a create-site drawer;
- assets from `GET /api/v1/assets`, with detail drawer;
- work orders from `GET /api/v1/work-orders`, with start and feedback-driven completion;
- model registry with staging/production promotion;
- executive KPIs from `GET /api/v1/reports/summary`;
- loading, empty and API error states, and a sign-out action that removes the token.

Tailwind CSS + shadcn/ui-style primitives (Radix under the hood) with Lucide icons. The
visual system is defined in [`../../DESIGN.md`](../../DESIGN.md) and
[`../../docs/design-system/`](../../docs/design-system/). Raw colors, gradients, emoji and
placeholder copy are rejected by `npm run lint:design`.

## Prerequisites

- Node.js 20.19+ or 22.12+ (the Vite 8 requirement) and npm.
- The IndustryGuard backend running on the gateway at <http://localhost:9080>. The console
  needs the gateway, identity, asset and alert services; PostgreSQL must be up for them.
  See [`../backend/README.md`](../backend/README.md) for the full backend procedure.

## Install and run

```bash
cd app/frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

The dev server is pinned to port **5173** because that is the gateway's default CORS
origin. If the port is busy, stop the other process rather than letting Vite move to a
different port.

### Demo login

The identity seeder creates this account when the identity database is empty (tenant
`demo`, role `ADMIN`):

```text
Email:    admin@industryguard.ma
Password: Password123!
```

`engineer@industryguard.ma` is also seeded with the same password and the `ENGINEER` role.
The seeder password can be changed on the backend with `INDUSTRYGUARD_SEED_PASSWORD`; in
that case use the configured value.

## Build and preview

```bash
npm run build
npm run preview
```

`npm run build` runs the design lint, type-checks with `tsc --noEmit` and writes the
production bundle to `dist/`. `npm run preview` serves that bundle at
<http://localhost:4173>.

Preview note: the gateway only allows `http://localhost:5173` by default. To call the API
from the preview origin, start the gateway with `INDUSTRYGUARD_CORS_ORIGINS` including
`http://localhost:4173` (for example
`INDUSTRYGUARD_CORS_ORIGINS=http://localhost:5173,http://localhost:4173`). The Vite dev
server on 5173 works with the gateway defaults.

## Configuration

The API origin defaults to `http://localhost:9080`. Override it at build/dev time with
`VITE_API_URL`:

```bash
# .env
VITE_API_URL=http://localhost:9080
```

`.env.example` contains the default. Vite only exposes variables prefixed with `VITE_`.

Authentication is a bearer JWT stored in `localStorage` under the key `accessToken`.
`src/api.ts` is the only module that reads, writes or clears the token, attaches the
`Authorization` header and translates API errors. A `401` from a stored session clears the
token and returns the user to the sign-in screen.

## Scripts

| Command | Purpose |
|---|---|
| `npm run dev` | Start the Vite dev server on <http://localhost:5173>. |
| `npm run lint:design` | Reject raw colors, gradients, emoji and placeholder copy in `src/`. |
| `npm run build` | Run the design lint, type-check and produce the production build in `dist/`. |
| `npm run preview` | Serve the built bundle on <http://localhost:4173>. |

## Layout

```text
src/
  api.ts                    gateway calls, token storage, typed API errors
  App.tsx                   session restore, login/logout, screen routing
  types.ts                  API response shapes
  utils.ts                  UTC formatting, IDs, initials
  styles.css                Tailwind entry; imports the shared tokens
  lib/utils.ts              shadcn cn() helper
  components/
    Dashboard.tsx           control-plane shell, scope, navigation, actions
    LoginScreen.tsx         sign-in form and demo account
    Brand.tsx               wordmark
    page.tsx                page header and metric primitives
    states.tsx              loading, empty and error states
    ui/                     button, input, table, panel, sheet, status badge, copy, skeleton
    tables/                 alert, asset, site and work-order tables
    sheets/                 alert, asset and create-site drawers
  views/                    overview, alerts, sites, assets, work orders, model registry, KPIs
scripts/check-design.mjs    design-system lint used by the build
```

The tokens live in `docs/design-system/tokens.css`; they are the only place raw color
values are allowed. The UI was visually reviewed at 1440×900 and 390×844.

The gateway remains the only entry point: no service port is called directly and there is
no second copy of the API base URL in the components.
