# Application infrastructure

One compose file with three profiles:

| Profile | What it starts |
|---|---|
| default | PostgreSQL 16 on host port **5433** and Kafka on **9094**, with one database per service |
| `app` | PostgreSQL plus the ten Spring Boot services (built from `../backend`) |
| `observability` | Prometheus on **9091** and Grafana on **3001** |

## Database

`init/01-databases.sql` creates one database per service (`identitydb`, `assetdb`,
`ingestiondb`, `inferencedb`, `alertdb`, `maintenancedb`, `notificationdb`,
`modelregistrydb`) on a fresh volume. An existing volume does not re-run it; create missing
databases or reset the demo volume:

```bash
docker compose -f docker/docker-compose.yml down -v
```

## Commands

```bash
# PostgreSQL only
docker compose -f docker/docker-compose.yml up -d

# containerized services (build the JARs first)
cd ../backend && ./mvnw -DskipTests package && cd ../..
docker compose -f docker/docker-compose.yml --profile app up -d --build

# monitoring
docker compose -f docker/docker-compose.yml --profile observability up -d
```

The gateway is published on <http://localhost:9080>. The `app` profile waits for each
service's actuator health before starting its dependants.
