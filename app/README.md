# IndustryGuard application

The application area contains the running platform and its delivery material:

| Path | What it is |
|---|---|
| `backend/` | Java 21 / Spring Boot microservices and the Maven reactor |
| `frontend/` | Operator console (next milestone; see its README) |
| `docker/` | PostgreSQL, Prometheus/Grafana and the containerized `app` profile |
| `docs/architecture/` | Sprint 1/2 architecture dossiers, UML and BPMN sources |
| `docs/adr/` | Architecture decision records |
| `tasks.json` | Backlog and pass flags |

## Services

| Service | Port | Responsibility |
|---|---|---|
| gateway | 9080 | Spring Cloud Gateway, CORS, public entry point |
| identity | 9081 | Tenants, users, login, JWT |
| asset | 9082 | Sites, machines, sensors |
| ingestion | 9083 | Measurement intake and inference forwarding |
| inference | 9084 | Python model bridge and prediction storage |
| alert | 9085 | Rules, deduplication, alert lifecycle |
| maintenance | 9086 | Work orders from alerts |
| notification | 9087 | Alert fan-out over webhook channels |
| reporting | 9088 | Read-only tenant summary |
| model registry | 9089 | Model versions and promotion |

## Commands

```powershell
cd backend
.\mvnw.cmd verify

cd ..
docker compose -f docker/docker-compose.yml up -d
powershell -File backend/scripts/smoke.ps1 -StopAfter

# containerized stack (everything incl. frontend + real ML model; from repo root: docker compose up -d --build)
docker compose -f docker/docker-compose.yml up -d --build

# monitoring
docker compose -f docker/docker-compose.yml --profile observability up -d
```

Kubernetes deployment, with Docker Desktop Kubernetes enabled:

```powershell
powershell -File k8s/build-images.ps1
powershell -File k8s/apply.ps1
powershell -File k8s/port-forward.ps1   # then http://localhost:30081
```

See `k8s/README.md`. The cluster runs PostgreSQL, Kafka, the ML stub, all ten Spring
services, the gateway and the Nginx frontend.

See `backend/README.md` for API examples and environment variables.
