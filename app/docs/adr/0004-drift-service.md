# ADR-0004 — Drift monitoring service (PSI over measurement windows)

## Status

Accepted (December 2026).

## Context

The console reserves a "Drift reports" area, but nothing computed drift. Measurements are
owned by `ingestion-service` (window + timestamp per sensor/asset, tenant-scoped). The
measurement list response did not expose raw windows, and no reference distribution or
report history existed.

## Decision

1. **Raw window read endpoint.** `ingestion-service` exposes
   `GET /api/v1/measurements/{id}/window` (tenant-scoped) returning the stored window for
   authorised analytics services. The list response stays lightweight.
2. **New bounded context `drift-service`** (port 9090, own database `driftdb`, Flyway
   `V1__drift_schema.sql`). It is stateless apart from a `drift_reports` history table
   (`tenant_id`, `asset_id`, `status`, `score`, window counts, threshold, generated_at;
   rows are never deleted).
3. **API through the gateway** (`/api/v1/drift/**`):
   - `GET /api/v1/drift?assetId=<uuid>` computes and persists a report for the caller's
     tenant. The service lists the tenant's measurements for that asset via
     `ingestion-service` (forwarding the bearer token), keeps the most recent
     `2 × DRIFT_REFERENCE_LIMIT` windows ordered by `capturedAt`, and fetches each window.
   - `GET /api/v1/drift/reports?assetId=` returns the tenant's persisted report history.
4. **Computation** (`DriftCalculator`) — PSI between the reference group (oldest half of
   the retained history) and the current group (newest half):
   - *amplitude*: every window is z-scored (zero mean, unit variance), all samples of each
     group are pooled and binned into ten equal-width bins derived from the reference
     min/max with clamped outer bins;
   - *spectrum*: a DFT splits positive-frequency energy into eight bands; the mean energy
     share of each band is compared as a categorical distribution.
   - PSI = Σ (p − q)·ln(p/q) with a 1e-6 floor on empty bins; the score is the mean of the
     two PSI values. `status = DRIFT_DETECTED` when `score >= threshold` (default 0.2),
     otherwise `HEALTHY`.
5. **No invented values.** With fewer than `DRIFT_MINIMUM_WINDOWS` (default 4) valid
   windows, the report is `INSUFFICIENT_DATA`, `score` is `null` and `featureScores` is
   empty. If `ingestion-service` is unreachable the endpoint answers 503. An asset with no
   measurement yields `INSUFFICIENT_DATA` with zero counts.

## Configuration

`INGESTION_URL` (default `http://localhost:9083`), `DRIFT_PSI_THRESHOLD` (0.2),
`DRIFT_REFERENCE_LIMIT` (10), `DRIFT_MINIMUM_WINDOWS` (4).

## Verification

`DriftIntegrationTest` covers: healthy report, drifting signal, insufficient data with
null score, persisted tenant-scoped reports with the caller's token forwarded to
ingestion, 503 when ingestion fails, and anonymous 401.

## Consequences

- Drift is on-demand per asset; scheduled computation and the console screen can be added
  on top of the same API later.
- Existing Compose volumes and Kubernetes PVCs must create `driftdb` once (documented in
  the READMEs); fresh installs get it from the init script.
