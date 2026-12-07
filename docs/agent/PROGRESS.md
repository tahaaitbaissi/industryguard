# Handoff Log — IndustryGuard platform

> Newest entry first. One entry per work session: what changed, what was verified, what is
> next, and any decision that affects the next agent. The backlog lives in
> `tasks.json`.

---

## 2026-12-07 — P12 CI and container images

### Done

- `.github/workflows/platform.yml`: Java 21, Maven cache, `./mvnw -B verify` on pushes and
  pull requests touching `platform/`.
- `platform/Dockerfile`: generic `eclipse-temurin:21-jre` runtime image selected with the
  `JAR_FILE` build argument; `platform/.dockerignore` keeps build contexts small.
- `app` compose profile: PostgreSQL plus the six services, service DNS names, healthchecks
  on every service, and `depends_on: service_healthy` ordering through the gateway.
- README documents the workflow, image build and app profile.

### Verified

- Workflow YAML parses.
- `docker build -f platform/Dockerfile --build-arg JAR_FILE=identity-service/...` succeeds.
- `docker compose --profile app config --quiet` succeeds.
- `docker compose --profile app up -d --build` brings the stack up in health order; the
  gateway health is UP and `login` + `POST /api/v1/sites` succeed through the containerized
  gateway.

### Decisions

- One generic Dockerfile with a build argument instead of six near-identical files.
- Healthchecks use the `curl` already present in the Temurin JRE image and the actuator
  endpoint, so the gateway only starts after its dependencies are actually ready.
- The containerized inference service reaches the host model through
  `host.docker.internal:8123`.

### Next

- TASK-P13 maintenance service, TASK-P14 notification service, TASK-P15 Kafka.

### Gotchas

- JARs must be built before the app profile (`./mvnw -DskipTests package`); the image only
  copies the packaged JAR.
- An existing PostgreSQL volume does not re-run the init script; create missing databases
  or reset the demo volume.

---

## 2026-12-07 — P11 observability

### Done

- Added `micrometer-registry-prometheus` to `common` (identity, asset, ingestion,
  inference, alert) and to the gateway.
- Every service exposes `/actuator/prometheus`; metrics carry
  `application=<spring.application.name>`.
- Added a `observability` compose profile with Prometheus (9091) and Grafana (3001) and a
  scrape configuration for the six services on the host.
- The smoke script now asserts `jvm_memory_used_bytes` is present before running the
  business flow.

### Verified

- `docker compose --profile observability config --quiet` — valid.
- `./mvnw verify` — BUILD SUCCESS, **27 tests, 0 failures** across eight modules.
- `SMOKE PASSED`, including `metrics: jvm_memory_used_bytes present`.

### Decisions

- Host ports 9091/3001 avoid collisions with the other local stack.
- Prometheus scrapes `host.docker.internal`; `extra_hosts: host-gateway` keeps the same
  file usable on Linux.
- Grafana starts with local admin/admin credentials and no persisted volume; it is a
  development convenience, not a production setup.

### Next

- TASK-P12 CI and container images.

### Gotchas

- The observability profile scrapes the services only while they run on the host; the
  containerised app profile is a separate stack.

---

## 2026-12-07 — P10 end-to-end demo

### Done

- Added `platform/scripts/stub_ml.py`, a deterministic FastAPI stand-in for the trained
  model (`POST /predict` returns class 1 with scores `[0.15, 0.85]`).
- Extended `platform/scripts/smoke.ps1` to start six services, ensure the five databases
  exist even on an old compose volume, start the stub when port 8123 is free, and run the
  full loop through the gateway.
- Demo flow: login → site → asset → sensor → first measurement (discovers the model
  label) → rule with threshold 1 → second measurement → OPEN alert → ACK.
- `-StopAfter` stops only the processes the script started.

### Verified

- `SMOKE PASSED` with the composed stack:
  - measurement `889d9b4d…` label `CLASS_1`
  - rule `8386da1b…`
  - alert `1667120a…` status `OPEN`, severity `HIGH`
  - acknowledgement returned `ACKNOWLEDGED`.
- The script also created the missing `ingestiondb` and `alertdb` on the existing
  PostgreSQL volume.

### Decisions

- The stub is explicitly a demo component, never a result source.
- The script discovers the predicted label instead of hard-coding `CLASS_1`, so it also
  works against the real model if that is already running.
- Database creation is idempotent in the script because Docker init scripts only run on a
  fresh volume.

### Next

- TASK-P11 observability.

### Gotchas

- Port 8123 is shared with the real model; the script only starts the stub when it is
  free.
- The stub process must be stopped with the services (`-StopAfter` does this).

---

## 2026-12-07 — P09 alert service

### Done

- New `alert-service` (port 9085, database `alertdb`): rules, per-rule/asset
  consecutive-anomaly state, alert creation, deduplication, `OPEN -> ACKNOWLEDGED ->
  CLOSED` lifecycle.
- Endpoints: `POST/GET /api/v1/rules`, `POST /api/v1/alerts/evaluate`,
  `GET /api/v1/alerts`, `POST /api/v1/alerts/{id}/ack`, `POST /api/v1/alerts/{id}/close`.
- Inference now posts every stored prediction to the alert engine; a failure is logged and
  never loses the prediction.
- Gateway routes `/api/v1/rules/**` and `/api/v1/alerts/**`; compose creates `alertdb`.

### Verified

- `./mvnw -pl alert-service,inference-service -am verify` — BUILD SUCCESS.
- Alert tests 5/5: threshold, dedup, ACK/CLOSE, counter reset, tenant isolation, 401.
- Inference tests 3/3, including the alert call assertion through WireMock.

### Decisions

- One OPEN or ACKNOWLEDGED alert per (rule, asset); the counter is not reset when the
  alert is created, so an open alert absorbs the following anomalies.
- The alert call is best-effort and synchronous in this milestone; Kafka replaces it in
  TASK-P15.
- Closing an alert is allowed from OPEN or ACKNOWLEDGED; re-acknowledging a closed alert
  returns 409.

### Next

- TASK-P10 end-to-end demo with a stub model.

### Gotchas

- Rule evaluation is per prediction; batching belongs to the Kafka milestone.

---

## 2026-12-07 — P08 ingestion service

### Done

- New `ingestion-service` (port 9083, database `ingestiondb`): `POST /api/v1/measurements`
  validates the sensor through the asset service, stores the window with a SHA-256
  checksum, and forwards it to inference.
- Idempotency key `(tenant, sensor, capturedAt, checksum)`; a replay returns the existing
  measurement with `duplicate=true`.
- Inference failures are non-fatal: the measurement is stored as `PENDING_INFERENCE`.
- Asset service gained `GET /api/v1/sensors/{id}` (tenant-scoped) for validation.
- Gateway route `/api/v1/measurements/**`; compose creates `ingestiondb`; README updated.

### Verified

- `./mvnw verify` — BUILD SUCCESS, **22 tests, 0 failures** (common 3, identity 6,
  asset 5, ingestion 5, inference 3; gateway builds).
- Ingestion tests use PostgreSQL Testcontainers and WireMock for both downstream calls.
- Duplicate replay calls inference exactly once.

### Decisions

- Validation forwards the caller's bearer token instead of re-implementing tenant logic.
- The window is stored as JSON text; JSONB is deferred until querying inside windows is
  needed.
- External calls stay synchronous inside the request for this milestone; Kafka replaces
  them in TASK-P15.

### Next

- TASK-P09 alert service.

### Gotchas

- `Window` length is not fixed by the Java service; the Python model owns its expected
  input size.
- WireMock's static `verify` targets port 8080; tests must call `server.verify(...)`.

---

## 2026-12-07 — Platform foundation green

### Done

- Adopted the ReguFlow working conventions for this repository in ``; the Java
  code lives in `platform/`, infrastructure in `docker/platform/`.
- Built the Maven reactor: `common`, `gateway`, `identity-service`, `asset-service`,
  `inference-service`.
- **common**: JJWT 0.12.6 issue/verify, `JwtAuthenticationFilter`, `TenantContext`,
  shared `ApiError` + `GlobalExceptionHandler`.
- **identity-service**: tenants, users, BCrypt login, `/api/v1/auth/me`, ADMIN-only user
  administration, Flyway V1, seeded demo tenant and accounts.
- **asset-service**: sites, assets and sensors, every query tenant-scoped, Flyway V1.
- **inference-service**: `POST /api/v1/predictions` calls the Python FastAPI model over
  HTTP, stores the result, returns 503 when the model is unavailable.
- **gateway**: routes auth/users, sites/assets/sensors and predictions; CORS.
- PostgreSQL 16 compose file with one database per service.
- Repeatable end-to-end script: `platform/scripts/smoke.ps1`.
- ADR-0001 records the bootstrap decisions (Boot 3.3.13/JJWT instead of the dossier's
  4.2/Keycloak for this milestone).

### Verified

- `./mvnw -f platform/pom.xml verify` — **BUILD SUCCESS**, 16 tests, 0 failures:
  common 3, identity 6, asset 4, inference 3; gateway builds.
- `docker compose -f docker/platform/docker-compose.yml config --quiet` — OK; the init
  script created `identitydb`, `assetdb`, `inferencedb`.
- Smoke through the gateway (port 9080): login → `/me` → create site → asset → sensor →
  list; prediction returns **503** without the Python model; anonymous request returns
  **401**.
- `SMOKE PASSED` on a clean second run.

### Decisions

- **Testcontainers 1.21.4** is pinned in the parent POM. Boot 3.3's managed 1.19.8 uses a
  Docker API below Docker 29's minimum (1.40) and fails with an empty 400; 1.21.4 works.
- The JWT filter is added **inside** each `SecurityFilterChain`; its servlet
  auto-registration is disabled in `CommonConfiguration`, otherwise it runs after Spring
  Security and every authenticated request is rejected.
- The ML `RestClient` uses `SimpleClientHttpRequestFactory` (HTTP/1.1). The default JDK
  HTTP client negotiates HTTP/2 and WireMock resets the stream (`RST_STREAM`).
- Host ports are **9080/9081/9082/9084** and PostgreSQL is published on **5433**, because
  the ReguFlow stack on this machine already owns 8080/8081/5432. All are env-overridable.
- Local demo only: JJWT + BCrypt identity service instead of Keycloak, synchronous calls
  instead of Kafka, Boot 3.3.13 instead of 4.2. See ADR-0001.

### Next

- TASK-P08: ingestion service (measurement intake, sensor validation, idempotency,
  forward to inference).
- TASK-P09: alert service (rules over predictions, dedup, OPEN/ACK/CLOSED lifecycle).
- TASK-P10: extend the smoke script into the full demo; then Kafka/Keycloak and the
  remaining dossier services.

### Gotchas

- The Python model artefact `outputs/service/cnn.pt` does not exist yet; the inference
  bridge correctly returns 503 until it is trained and served with
  `uvicorn ig4.service:app --port 8123`.
- Docker Desktop must be running for Testcontainers; the integration tests need it.
- The `UserDetailsServiceAutoConfiguration` generated-password warning in startup logs is
  harmless: the JWT chain is authoritative.
- The root has no git repository yet; the commit rule is suspended until one is created.
- `platform/runlogs/`, `platform/*.log` and `target/` are ignored by
  `platform/.gitignore`.
