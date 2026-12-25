# IndustryGuard backend (Java microservices)

This folder is the Java 21 / Spring Boot side of IndustryGuard. It implements the
microservice architecture described in [`../docs/architecture`](../docs/architecture) for
the parts that are needed first, and it bridges to the Python model in
[`../../ml/ig4`](../../ml/ig4).

## Modules

| Module | Port | Responsibility |
|---|---|---|
| `gateway` | 9080 | Spring Cloud Gateway, single public entry point, CORS |
| `identity-service` | 9081 | Keycloak OIDC bridge: login, `/me`, ADMIN Admin-API user proxy |
| `asset-service` | 9082 | Sites, machines and sensors |
| `ingestion-service` | 9083 | Measurement intake, sensor validation, inference forwarding, raw window endpoint |
| `inference-service` | 9084 | Resolves PRODUCTION model, calls the Python model, stores predictions, outbox relay |
| `alert-service` | 9085 | Rules over predictions, SLA, alert lifecycle, idempotent Kafka consumer + DLT |
| `maintenance-service` | 9086 | Work orders created from alerts and technician feedback |
| `notification-service` | 9087 | Alert fan-out over webhook channels with attempts and retry API |
| `reporting-service` | 9088 | Live tenant KPI summary |
| `model-registry-service` | 9089 | Model versions, stages and production promotion |
| `drift-service` | 9090 | PSI drift reports over stored measurement windows |
| `common` | — | Shared OAuth2 JWT decoder, Keycloak role converter, tenant filter, error body |

Keycloak is the only token issuer: every service validates RS256 access tokens against the realm
JWK set. Drift monitoring and event reliability (outbox, idempotency, dead-letter topic) are
implemented; remaining backlog items are tracked in `../tasks.json`.

## Prerequisites

- Java 21 and the bundled Maven wrapper (`./mvnw`).
- Docker Desktop for PostgreSQL and Testcontainers.
- The Python environment in `../../ml/.venv` with FastAPI and the model.

## 1. Start infrastructure

The recommended path is the full Docker stack from the repository root
(`docker compose up -d --build`), which includes Keycloak and the real ML service. For native
service development, start only PostgreSQL and Kafka:

```bash
docker compose -f ../docker/docker-compose.yml up -d postgres kafka
```

The init script creates `identitydb`, `assetdb`, `ingestiondb`, `inferencedb`, `alertdb`,
`maintenancedb`, `notificationdb`, `modelregistrydb` and `driftdb` on first start. PostgreSQL is published on **5433** and Kafka on **9094**
by default so they do not collide with other local stacks; override with
`INDUSTRYGUARD_PG_PORT` or edit the compose file.

## 2. Start the Python model (optional for identity/asset)

```bash
cd ../../ml
.venv/Scripts/python -m uvicorn ig4.service:app --port 8123
```

The inference service expects `POST /predict {"window":[...]}` to return
`{"class":<int>,"scores":[...]}`. When the model is unavailable the API answers 503; the
rest of the platform keeps working.

## 3. Start the services

```bash
./mvnw -pl identity-service spring-boot:run
./mvnw -pl asset-service spring-boot:run
./mvnw -pl ingestion-service spring-boot:run
./mvnw -pl inference-service spring-boot:run
./mvnw -pl alert-service spring-boot:run
./mvnw -pl maintenance-service spring-boot:run
./mvnw -pl notification-service spring-boot:run
./mvnw -pl reporting-service spring-boot:run
./mvnw -pl model-registry-service spring-boot:run
./mvnw -pl gateway spring-boot:run
```

Or build once and run the jars:

```bash
./mvnw -DskipTests package
java -jar identity-service/target/identity-service-1.0.0-SNAPSHOT.jar
```

## Environment variables

| Variable | Default | Used by |
|---|---|---|
| `KEYCLOAK_JWK_SET_URI` | `http://localhost:8090/realms/industryguard/protocol/openid-connect/certs` | all services (token validation) |
| `KEYCLOAK_URL` / `KEYCLOAK_REALM` / `KEYCLOAK_CLIENT_ID` | `http://localhost:8090` / `industryguard` / `industryguard-api` | identity |
| `KEYCLOAK_ADMIN_USERNAME` / `KEYCLOAK_ADMIN_PASSWORD` | `admin` / `admin` (local demo only) | identity (Admin REST proxy) |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` | `industryguard` | all services |
| `IDENTITY_DB_URL` | `jdbc:postgresql://localhost:5433/identitydb` | identity |
| `ASSET_DB_URL` | `jdbc:postgresql://localhost:5433/assetdb` | asset |
| `INGESTION_DB_URL` | `jdbc:postgresql://localhost:5433/ingestiondb` | ingestion |
| `INFERENCE_DB_URL` | `jdbc:postgresql://localhost:5433/inferencedb` | inference |
| `ALERT_DB_URL` | `jdbc:postgresql://localhost:5433/alertdb` | alert |
| `MAINTENANCE_DB_URL` | `jdbc:postgresql://localhost:5433/maintenancedb` | maintenance |
| `NOTIFICATION_DB_URL` | `jdbc:postgresql://localhost:5433/notificationdb` | notification |
| `MODEL_REGISTRY_DB_URL` | `jdbc:postgresql://localhost:5433/modelregistrydb` | model registry |
| `DRIFT_DB_URL` | `jdbc:postgresql://localhost:5433/driftdb` | drift |
| `DRIFT_PORT` | `9090` | drift |
| `DRIFT_PSI_THRESHOLD` / `DRIFT_REFERENCE_LIMIT` / `DRIFT_MINIMUM_WINDOWS` | `0.2` / `10` / `4` | drift |
| `INDUSTRYGUARD_ML_URL` | `http://localhost:8123` | inference |
| `MODEL_REGISTRY_URL` | `http://localhost:9089` | inference (production model lookup) |
| `INDUSTRYGUARD_MODEL_NAME` | `industryguard-cnn` | inference (logical model name) |
| `INDUSTRYGUARD_SEED_PASSWORD` | `Password123!` | identity seeder |
| `ASSET_URL` | `http://localhost:9082` | ingestion, reporting, gateway |
| `INFERENCE_URL` | `http://localhost:9084` | ingestion, gateway |
| `INGESTION_URL` | `http://localhost:9083` | reporting, gateway |
| `ALERT_URL` | `http://localhost:9085` | maintenance, reporting, gateway |
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9094` | inference, alert, notification |
| `GATEWAY_PORT` / `IDENTITY_PORT` / `ASSET_PORT` / `INGESTION_PORT` / `INFERENCE_PORT` | `9080` / `9081` / `9082` / `9083` / `9084` | matching service |
| `ALERT_PORT` | `9085` | alert |
| `MAINTENANCE_PORT` | `9086` | maintenance |
| `NOTIFICATION_PORT` | `9087` | notification |
| `REPORTING_PORT` | `9088` | reporting |
| `MODEL_REGISTRY_PORT` | `9089` | model registry |

## Demo accounts

Defined in the Keycloak realm `industryguard` (`app/docker/keycloak/realm-industryguard.json`,
tenant `11111111-1111-1111-1111-111111111111`):

| Email | Role |
|---|---|
| `admin@industryguard.ma` | `ADMIN` |
| `engineer@industryguard.ma` | `ENGINEER` |

Both use `Password123!`. Keycloak is the only token issuer; every service validates the
RS256 access token against the realm JWK set (`KEYCLOAK_JWK_SET_URI`) and maps Keycloak
realm roles to Spring `ROLE_*` authorities. Identity-service no longer stores users or
passwords: `/api/v1/auth/login` proxies the Keycloak direct-access grant, `/auth/me` reads
the token claims and `/api/v1/users` (ADMIN only) calls the Keycloak Admin REST API. The
Keycloak bootstrap admin (`admin` / `admin`, local demo only) is used by that admin proxy.

## API examples

```bash
# login
curl -s -X POST http://localhost:9080/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@industryguard.ma","password":"Password123!"}'

# create a site (replace TOKEN)
curl -s -X POST http://localhost:9080/api/v1/sites \
  -H "Authorization: Bearer TOKEN" -H 'Content-Type: application/json' \
  -d '{"name":"Casablanca plant","country":"MA"}'

# ingest a measurement (replace SENSOR_ID and TOKEN)
curl -s -X POST http://localhost:9080/api/v1/measurements \
  -H "Authorization: Bearer TOKEN" -H 'Content-Type: application/json' \
  -d '{"sensorId":"SENSOR_ID","capturedAt":"2026-12-07T10:00:00Z","window":[0.1,0.2,0.3],"samplingRateHz":12000}'

# resolve the active production model (tenant-scoped)
curl -s "http://localhost:9080/api/v1/models/production?name=industryguard-cnn" \
  -H "Authorization: Bearer TOKEN"

# predict from a window (replace ASSET_ID and TOKEN); requires a PRODUCTION model
# named industryguard-cnn in the caller's tenant
curl -s -X POST http://localhost:9080/api/v1/predictions \
  -H "Authorization: Bearer TOKEN" -H 'Content-Type: application/json' \
  -d '{"assetId":"ASSET_ID","window":[0.1,0.2,0.3,0.4]}'

# drift report for one asset (computed from the tenant's stored measurement windows)
curl -s "http://localhost:9080/api/v1/drift?assetId=ASSET_ID" \
  -H "Authorization: Bearer TOKEN"

# persisted drift report history for that asset
curl -s "http://localhost:9080/api/v1/drift/reports?assetId=ASSET_ID" \
  -H "Authorization: Bearer TOKEN"

# tenant-wide KPI summary or site-scoped KPI summary (optional siteId UUID)
curl -s "http://localhost:9080/api/v1/reports/summary" \
  -H "Authorization: Bearer TOKEN"
curl -s "http://localhost:9080/api/v1/reports/summary?siteId=SITE_ID" \
  -H "Authorization: Bearer TOKEN"

# partially update an alert rule (name, severity, consecutiveThreshold >= 1, anomalyLabel)
curl -s -X PATCH "http://localhost:9080/api/v1/rules/RULE_ID" \
  -H "Authorization: Bearer TOKEN" -H 'Content-Type: application/json' \
  -d '{"severity":"CRITICAL","consecutiveThreshold":3}'

# deactivate or reactivate an alert rule (idempotent; 404 for unknown or foreign-tenant IDs)
curl -s -X POST "http://localhost:9080/api/v1/rules/RULE_ID/deactivate" \
  -H "Authorization: Bearer TOKEN"
curl -s -X POST "http://localhost:9080/api/v1/rules/RULE_ID/activate" \
  -H "Authorization: Bearer TOKEN"
```

`GET /api/v1/reports/summary` accepts an optional `siteId` query parameter (UUID). When omitted, KPIs aggregate across the entire tenant; when provided, assets, alerts, work orders, and measurements are scoped to that site (returning a zeroed summary with `assets = 0` for an empty, unknown, or foreign-tenant site, and `400 Bad Request` for an invalid UUID).

Alert rule updates (`PATCH /api/v1/rules/{id}`) only overwrite non-null fields (`name`, `severity`, `consecutiveThreshold >= 1`, `anomalyLabel`), ignore unknown/immutable fields, reject invalid values with `400 Bad Request`, and return `404 Not Found` for unknown or foreign-tenant rule IDs. Deactivating a rule stops new alerts from being raised on subsequent evaluations while leaving existing alerts untouched.

Inference resolves the active `PRODUCTION` version from `model-registry-service` on every
prediction and answers 503 when none is registered or the registry is unreachable. The
prediction stores `modelVersion` alongside `modelName`, and the ML service receives the
model identity as metadata. Register and promote a version of `industryguard-cnn` in the
Model registry screen (or let the smoke script bootstrap it) before sending measurements.

## End-to-end demo

```powershell
powershell -File scripts/smoke.ps1          # from app/backend/
# or from the repository root, stopping what the script started:
powershell -File app/backend/scripts/smoke.ps1 -StopAfter
```

The script brings up PostgreSQL and any missing service, starts
`scripts/stub_ml.py` if port 8123 is free, then runs the whole loop through the gateway:
login → site → asset → sensor → measurement → rule → alert → acknowledgement. The stub is
a deterministic stand-in for the trained model, not a result. If a real ML service is
already listening on 8123, the script uses it and reads the returned label to configure the
rule.

## Tests

```bash
./mvnw verify
```

Unit tests cover the JWT; integration tests use PostgreSQL 16 Testcontainers and, for the
inference bridge, WireMock.

## CI and container images

- `.github/workflows/backend.yml` runs `./mvnw -B verify` on Java 21 for every change under
  `app/backend/`.
- `Dockerfile` is a generic runtime image; the JAR is selected with the `JAR_FILE` build
  argument.
- The full stack is built from the repository root after packaging the JARs:

```bash
./mvnw -DskipTests package
# from the repository root
docker compose up -d --build
```

The gateway is on <http://localhost:9080> and the console on <http://localhost:5173>. The
inference container calls the real ML service at `http://ml:8123` and resolves the active model
from `model-registry:9089`; Keycloak runs at `keycloak:8090` with the imported realm. If the
PostgreSQL volume predates a service database (for example `driftdb`), create it or reset the
demo volume with `docker compose down -v`.

## Observability

Every service exposes `/actuator/prometheus` with the common tag
`application=<service-name>`. The local stack adds Prometheus and Grafana:

```bash
docker compose -f ../docker/docker-compose.yml --profile observability up -d
```

- Prometheus: <http://localhost:9091>
- Grafana: <http://localhost:3001> (`admin` / `admin`)

The scrape configuration lives in `../docker/observability/prometheus.yml` and targets the
ten services on the host.

## Rules and conventions

In short: controller → service → repository, DTOs are
records, every entity is tenant-scoped, every schema change is a Flyway migration, and a
task is done only when `./mvnw verify` is green.
