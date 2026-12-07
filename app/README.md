# IndustryGuard application

The application area contains the running platform and its delivery material:

| Path | What it is |
|---|---|
| `backend/` | Java 21 / Spring Boot microservices and the Maven reactor |
| `frontend/` | Operator console (next milestone; see its README) |
| `docker/` | PostgreSQL, Prometheus/Grafana and the containerized `app` profile |
| `docs/architecture/` | Sprint 1/2 architecture dossiers, UML and BPMN sources |
| `docs/adr/` | Architecture decision records |
| `` | Handoff log |
| `tasks.json` | Backlog and pass flags |
| `` | Binding engineering rules |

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

## Commands

```powershell
cd backend
.\mvnw.cmd verify

cd ..
docker compose -f docker/docker-compose.yml up -d
powershell -File backend/scripts/smoke.ps1 -StopAfter

# containerized stack
docker compose -f docker/docker-compose.yml --profile app up -d --build

# monitoring
docker compose -f docker/docker-compose.yml --profile observability up -d
```

See `backend/README.md` for API examples and environment variables.
