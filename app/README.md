# IndustryGuard application

The application area contains the running microservices platform and its delivery material.
The top-level [`../README.md`](../README.md) presents the project, architecture, screenshots and
the complete getting-started guide; this file summarises the application folders.

| Path | What it is |
|---|---|
| `backend/` | Java 21 / Spring Boot microservices and the Maven reactor (10 domain services, gateway, common) |
| `frontend/` | React + Vite + Tailwind operator console served by Nginx |
| `docker/` | PostgreSQL, Kafka, Keycloak realm import, Compose services, Prometheus/Grafana profile |
| `k8s/` | Docker Desktop Kubernetes manifests, image build, apply/delete and port-forward scripts |
| `docs/architecture/` | Sprint 1/2 architecture dossiers, UML and BPMN sources |
| `docs/adr/` | Architecture decision records (bootstrap, registry contract, event reliability, drift, Keycloak) |
| `tasks.json` | Backlog and pass flags |

## Services

| Service | Port | Responsibility |
|---|---|---|
| gateway | 9080 | Spring Cloud Gateway, CORS, public entry point |
| identity | 9081 | Keycloak OIDC bridge: login, `/me`, ADMIN user proxy |
| asset | 9082 | Sites, assets, sensors |
| ingestion | 9083 | Measurement intake, idempotency, raw window endpoint |
| inference | 9084 | Registry lookup, Python model call, prediction storage, outbox relay |
| alert | 9085 | Rules, deduplication, SLA, alert lifecycle, idempotent Kafka consumer |
| maintenance | 9086 | Work orders from alerts and technician feedback |
| notification | 9087 | Webhook fan-out with attempts and retry API |
| reporting | 9088 | Live tenant KPI summary |
| model-registry | 9089 | Model versions, stages and production promotion |
| drift | 9090 | PSI drift reports over stored measurement windows |
| ml (Python) | 8123 | FastAPI + PyTorch CNN1D inference service |

Every service validates Keycloak access tokens against the realm JWK set; there are no
locally self-signed tokens. Each domain service owns its PostgreSQL database (Flyway).

## Commands

From the repository root (see the root README for prerequisites):

```powershell
# backend tests
cd app\backend
.\mvnw.cmd verify
cd ..\..

# full stack: PostgreSQL, Kafka, Keycloak, services, gateway, console, real CNN model
docker compose up -d --build

# end-to-end scenario against the running stack
powershell -File app/backend/scripts/smoke.ps1

# monitoring profile (Prometheus :9091, Grafana :3001)
docker compose -f app/docker/docker-compose.yml --profile observability up -d
```

Kubernetes deployment with Docker Desktop Kubernetes enabled:

```powershell
powershell -File app/k8s/build-images.ps1
powershell -File app/k8s/apply.ps1
powershell -File app/k8s/port-forward.ps1   # then http://localhost:30081
```

See [`k8s/README.md`](k8s/README.md) for details. The namespace runs PostgreSQL, Kafka, Keycloak,
the real CNN image, all domain services and gateway, and the Nginx frontend.

See [`backend/README.md`](backend/README.md) for API examples and environment variables,
[`frontend/README.md`](frontend/README.md) for the console, and [`../DESIGN.md`](../DESIGN.md) for
the UI design system.
