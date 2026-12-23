# ADR-0002 — Inference resolves the active model from the model registry

## Status

Accepted (December 2026).

## Context

`inference-service` used to hard-code `"industryguard-cnn"` when storing a prediction.
`model-registry-service` already stored versions, stages, metrics and a SHA-256 checksum
and enforced one `PRODUCTION` version per model name (ADMIN-only promotion), but nothing
consumed that state. Promoting a version therefore had no effect on predictions and no
stored prediction identified which version served it.

## Decision

1. `model-registry-service` exposes
   `GET /api/v1/models/production?name=<model>` returning the single `PRODUCTION` version
   of that name for the caller's tenant, or 404 when none exists.
2. `inference-service` resolves the logical model name configured by
   `INDUSTRYGUARD_MODEL_NAME` (default `industryguard-cnn`) through the registry on every
   prediction, forwarding the caller's bearer token so the lookup is tenant-scoped. It
   sends `{name, version, checksum}` to the ML service as metadata, stores `modelName` and
   `modelVersion` on the prediction (`V2__prediction_model_version.sql`) and returns them
   in the API. If no production version exists or the registry is unreachable, it answers
   `503` with a problem body — there is no silent fallback to a hard-coded identity.
3. The ML service (`ml/ig4/service.py`) accepts the optional `model` metadata block and
   echoes it in the response. It does not choose between artifacts.

## Artifact contract — what is stored/checked today and what is not

- **Stored and authoritative:** model name, version, stage, SHA-256 checksum and metrics in
  the registry; model name and version on every stored prediction; model identity sent to
  the ML service on each call.
- **Deployment responsibility:** the Python service still loads one checkpoint from
  `IG_MODEL` (`outputs/service/cnn.pt` bind-mounted in Compose, built into the image for
  Kubernetes). There is no per-version artifact store or hot-switch mechanism yet. The
  registry checksum is audit metadata: the ML service does **not** reject a request whose
  checksum differs from the loaded file, so operators must promote only versions whose
  artifact matches the deployed checkpoint. Switching artifacts requires redeploying the
  ML service with the matching weights.
- **Future work:** content-addressed artifact storage and checksum enforcement at load
  time can be added behind the `model` metadata block without changing the inference API.

## Consequences

- Promoting a version in the registry changes what the next prediction reports, with no
  rebuild (verified by `PredictionIntegrationTest.followsPromotionWithoutRebuild`).
- A fresh tenant must register and promote a `PRODUCTION` version of
  `industryguard-cnn` before measurements can be predicted; the smoke script bootstraps
  one automatically.
- One extra HTTP call (5 s connect timeout) sits on the prediction path; a short cache can
  be added later if latency matters.
