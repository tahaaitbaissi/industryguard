![IndustryGuard](docs/images/readme/banner.svg)

# IndustryGuard

*From a vibration signal to a closed maintenance work order.*

![Java](https://img.shields.io/badge/Java-21-ED8B00?style=for-the-badge&logo=openjdk&logoColor=white)
![Spring Boot](https://img.shields.io/badge/Spring_Boot-3.3.13-6DB33F?style=for-the-badge&logo=springboot&logoColor=white)
![Apache Kafka](https://img.shields.io/badge/Apache_Kafka-KRaft-231F20?style=for-the-badge&logo=apachekafka&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Keycloak](https://img.shields.io/badge/Keycloak-26_OIDC-4D4D4D?style=for-the-badge&logo=keycloak&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?style=for-the-badge&logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-CNN1D-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose_v2-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-Manifests-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-2EA44F?style=for-the-badge&logo=opensourceinitiative&logoColor=white)

[![Backend CI](https://github.com/tahaaitbaissi/industryguard/actions/workflows/backend.yml/badge.svg)](https://github.com/tahaaitbaissi/industryguard/actions/workflows/backend.yml)
[![Frontend CI](https://github.com/tahaaitbaissi/industryguard/actions/workflows/frontend.yml/badge.svg)](https://github.com/tahaaitbaissi/industryguard/actions/workflows/frontend.yml)

## Overview

**IndustryGuard** is an open-source microservices platform that turns predictive-maintenance
model outputs into an operable maintenance process. A vibration window is validated, scored by
a real CNN inference service, turned into a deduplicated alert with a severity and an SLA, triaged
by an operator, converted into a work order completed with technician feedback, and summarised as
live KPIs. Model versions are governed through a registry, signal drift is monitored with PSI
reports, and every service is protected by Keycloak / OpenID Connect with tenant-scoped access.

The repository has two complementary areas:

| Folder | Contents |
|---|---|
| [`app/`](app/) | Java 21 / Spring Boot microservices, React operator console, Docker stack, Kubernetes manifests, architecture dossiers and ADRs |
| [`ml/`](ml/) | Python / PyTorch study: datasets, training scripts, executed notebooks, paper and the exported CNN inference service |
| [`rapport-ms/`](rapport-ms/) | SoftwareX article on the microservices platform, its source and generated diagrams |
| [`docs/design-system/`](docs/design-system/) | Design tokens and UI rules used by the console |

## Table of Contents

- [Overview](#overview)
- [Why IndustryGuard?](#why-industryguard)
- [Screenshots](#screenshots)
- [Software Architecture](#software-architecture)
  - [Microservices overview](#microservices-overview)
  - [Reliable event flow](#reliable-event-flow)
  - [Model governance and drift](#model-governance-and-drift)
- [Features](#features)
- [Technical Stack](#technical-stack)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Access points and demo accounts](#access-points-and-demo-accounts)
  - [Kubernetes deployment](#kubernetes-deployment)
  - [Native development and tests](#native-development-and-tests)
- [Usage and API examples](#usage-and-api-examples)
- [Verification](#verification)
- [Documentation and deliverables](#documentation-and-deliverables)
- [Contributing](#contributing)
- [Contributors](#contributors)
- [Contact](#contact)
- [License](#license)
- [Acknowledgements](#acknowledgements)

---

## Why IndustryGuard?

Most predictive-maintenance papers stop at an offline score. IndustryGuard provides the software
layer that makes a model usable in an industrial workflow:

- **End-to-end maintenance loop** — signal ingestion → inference → rule evaluation → alert with
  SLA → acknowledgement → work order with verdict, root cause, spare parts → live KPIs.
- **Tenant-scoped microservices** — ten Spring Boot domain services behind a gateway, each with
  its own PostgreSQL database and Flyway schema; no shared tables and no cross-service JPA.
- **Reliable event-driven alerting** — transactional outbox in inference, scheduled relay to
  Kafka, idempotent alert consumer, retries and dead-letter topic (`industryguard.predictions.DLT`).
- **Keycloak / OIDC security** — RS256 tokens validated as OAuth2 resource servers, realm roles
  mapped to `ROLE_*` authorities, tenant claim enforced on every query.
- **Model governance** — model versions with checksum and metrics, ADMIN-only production
  promotion, one `PRODUCTION` version per model name, inference resolving the live version.
- **Drift monitoring** — PSI over z-scored amplitude distribution and spectral band shares,
  persisted reports with explicit `HEALTHY`, `DRIFT_DETECTED` and `INSUFFICIENT_DATA` states.
- **One-command deployment** — the full stack (PostgreSQL, Kafka, Keycloak, services, gateway,
  console and real CNN model) runs with Docker Compose; Kubernetes manifests are provided.
- **Tested and documented** — 61 integration tests (Testcontainers + WireMock), an end-to-end
  smoke script, five architecture decision records and architecture dossiers.

## Screenshots

| Fleet overview | Alerts queue |
|---|---|
| ![Fleet overview](docs/images/readme/overview.jpg) | ![Alerts queue](docs/images/readme/alerts.jpg) |

| Model registry | Executive KPIs |
|---|---|
| ![Model registry](docs/images/readme/models.jpg) | ![Executive KPIs](docs/images/readme/kpis.jpg) |

The operator console is a light, flat, sentence-case interface built with React, Vite, Tailwind CSS
and shared UI primitives. Statuses are shown as a coloured dot + label, timestamps are UTC, and the
site scope selector drives every view.

## Software Architecture

![IndustryGuard architecture](docs/images/readme/architecture.png)

The platform follows an edge-and-services architecture. The **API Gateway** (Spring Cloud Gateway,
port `9080`) is the single public entry point and routes `/api/v1/**` to the services. The
**operator console** is served by Nginx (which proxies `/api/` to the gateway). **Keycloak 26** is
the only token issuer: every service validates the RS256 token against the realm JWK set, maps
realm roles (`ADMIN`, `ENGINEER`, `OPERATOR`, `VIEWER`) to Spring authorities, reads the `tenant`
claim and scopes all rows by it. Services communicate through synchronous HTTP DTOs (caller token
forwarded) and through the `industryguard.predictions` Kafka topic.

### Microservices overview

| Service | Port | Responsibility | Owned data |
|---|---|---|---|
| `gateway` | 9080 | Spring Cloud Gateway, routing, CORS | stateless |
| `identity-service` | 9081 | Keycloak OIDC bridge: login, `/me`, ADMIN user proxy | stateless |
| `asset-service` | 9082 | Sites, assets, sensors | `assetdb` |
| `ingestion-service` | 9083 | Measurement intake, idempotency, raw-window endpoint | `ingestiondb` |
| `inference-service` | 9084 | Registry lookup, ML call, prediction storage, outbox relay | `inferencedb` |
| `alert-service` | 9085 | Rules, SLA, dedup, alert lifecycle, idempotent consumer | `alertdb` |
| `maintenance-service` | 9086 | Work orders and technician feedback | `maintenancedb` |
| `notification-service` | 9087 | Webhook fan-out with attempts and retry API | `notificationdb` |
| `reporting-service` | 9088 | Live KPI summary via HTTP fan-out | stateless |
| `model-registry-service` | 9089 | Model versions, stages, checksum, promotion | `modelregistrydb` |
| `drift-service` | 9090 | PSI drift reports over stored windows | `driftdb` |
| `ml` (Python) | 8123 | FastAPI + PyTorch CNN1D inference | `cnn.pt` artifact |

Every schema is created by Flyway migrations; the shared module `common` provides error handling,
tenant context, security converters and the JWT decoder configuration.

### Reliable event flow

![Event pipeline](docs/images/readme/event-pipeline.png)

`inference-service` writes the prediction and an `outbox_events` row in the **same database
transaction**. A scheduled `OutboxRelay` publishes pending events to Kafka and marks them published
only after the broker accepts the send; a failing broker leaves the row pending with an incremented
`attempts` counter and retries on the next poll (at-least-once). `alert-service` records every
evaluated `predictionId` in `processed_predictions` in the same transaction as the rule counters and
alerts, so redelivery never double-counts anomalies. Poison messages are retried twice and routed to
`industryguard.predictions.DLT` with standard `kafka_dlt-*` headers.

### Model governance and drift

![Model governance and drift](docs/images/readme/governance-drift.png)

`model-registry-service` stores version metadata (name, version, SHA-256 checksum, metrics, stage).
Promotion to `PRODUCTION` is ADMIN-only and archives the previous production version. On every
prediction, `inference-service` resolves the active production version, forwards the model identity
to the ML service, and stores `modelName` and `modelVersion`; if no production version exists or the
registry is unreachable, it answers `503`. `drift-service` compares oldest vs newest windows of an
asset with a PSI score (z-scored amplitude distribution + eight spectral band shares), persists each
assessment and returns `INSUFFICIENT_DATA` with a null score rather than inventing values.

## Features

- **Identity and access** — Keycloak login, `/me` from token claims, tenant-scoped user
  administration for ADMIN users, role checks in every service.
- **Asset registry and ingestion** — create sites, assets and sensors; idempotent measurements
  keyed by sensor, timestamp and window checksum; raw window retrieval for analytics.
- **Prediction and model governance** — register versions, promote to production on the Model
  registry page, resolve active version per prediction, store model identity.
- **Alerting** — configurable rules (asset, anomaly label, consecutive threshold, severity),
  duplicate-free alerts, SLA due time per severity, `OPEN → ACKNOWLEDGED → CLOSED` lifecycle.
- **Maintenance feedback** — work orders from alerts, completion with verdict
  (`CONFIRMED` / `FALSE_POSITIVE`), root cause, confirmed label, notes and spare parts.
- **Reporting and drift** — live KPI summary (acknowledgement rate, SLA breaches, MTTR, completed
  work orders, measurements, assets) and persisted drift reports.
- **Notification delivery** — webhook fan-out with attempts, `SENT`/`FAILED` status and retry API.
- **Operator console** — fleet overview, alert queue, work orders, sites, assets, model registry,
  KPI reports, site scope selector, UTC timestamps, responsive 1440×900 and 390×844 layouts.
- **Observability** — Actuator health and Prometheus metrics on every service; optional
  Prometheus + Grafana Compose profile.
- **Deployment** — Docker Compose stack and Docker Desktop Kubernetes manifests with probes,
  resources, ConfigMap/Secret and Keycloak realm import.

## Technical Stack

**Backend**
- Java 21, Spring Boot 3.3.13, Spring Cloud Gateway, Spring Security OAuth2 Resource Server
- Spring Data JPA, Flyway, PostgreSQL 16, Apache Kafka (KRaft), Maven wrapper
- Keycloak 26 (OpenID Connect), JJWT replaced by Nimbus JWK validation

**Frontend**
- React 18, TypeScript 5.9, Vite 8, Tailwind CSS 3, Radix UI primitives, Lucide icons
- Nginx 1.27 production image

**Machine Learning (serving)**
- Python 3.12, FastAPI 0.115, PyTorch CPU, Uvicorn
- Trained CNN1D checkpoint `ml/outputs/service/cnn.pt` (outside Git, distributed via Release)

**Infrastructure**
- Docker Desktop / Docker Compose v2, Kubernetes manifests + Kustomize, PowerShell helper scripts
- Prometheus + Grafana optional profile

## Repository Structure

```text
industryguard/
├── app/
│   ├── backend/                  # Maven reactor: 10 domain services, gateway, common
│   │   ├── common/               # Security decoder, tenant filter, errors
│   │   ├── gateway/              # Spring Cloud Gateway (:9080)
│   │   ├── identity-service/     # Keycloak OIDC bridge (:9081)
│   │   ├── asset-service/        # Sites, assets, sensors (:9082)
│   │   ├── ingestion-service/    # Measurements & raw windows (:9083)
│   │   ├── inference-service/    # ML bridge, registry lookup, outbox (:9084)
│   │   ├── alert-service/        # Rules, alerts, SLA, Kafka consumer (:9085)
│   │   ├── maintenance-service/  # Work orders & feedback (:9086)
│   │   ├── notification-service/ # Webhook delivery (:9087)
│   │   ├── reporting-service/    # KPI aggregation (:9088)
│   │   ├── model-registry-service/ # Model versions & promotion (:9089)
│   │   ├── drift-service/        # PSI drift reports (:9090)
│   │   └── scripts/smoke.ps1     # End-to-end scenario through the gateway
│   ├── frontend/                 # React operator console + Nginx Dockerfile
│   ├── docker/                   # PostgreSQL/Kafka/Keycloak compose, realm import, init SQL
│   ├── k8s/                      # Kubernetes manifests, build/apply/port-forward scripts
│   └── docs/                     # Architecture dossiers, ADRs 0001–0005
├── ml/
│   ├── ig4/                      # Inference service + training/benchmark package
│   ├── outputs/                  # Final artifacts & weights (git-ignored, Release zip)
│   ├── notebooks/                # Executed notebooks
│   ├── paper2/                   # Final ML paper
│   └── soutenance/               # Defense guide and presentation sources
├── rapport-ms/                   # SoftwareX microservices article + diagrams
├── docs/
│   ├── design-system/            # Tokens, components, anti-slop checklist
│   └── images/readme/            # README screenshots & diagrams
├── docker-compose.yml            # Root entry point -> app/docker/docker-compose.yml
├── LICENSE                       # MIT License
└── DESIGN.md                     # UI design system contract
```

## Getting Started

### Prerequisites

| Requirement | Why | Notes |
|---|---|---|
| **Git** | clone the repository | any recent version |
| **Docker Desktop** with Compose v2 | builds and runs the full stack (16 containers) | Kubernetes optional; 8 GB RAM free recommended |
| **JDK 21** | builds the backend JARs packaged into the service images | Maven wrapper is bundled (`mvnw` / `mvnw.cmd`) |
| **GitHub Release artifact** | trained CNN weights are not stored in Git | `industryguard-ml-artifacts-v1.zip` from release `v1.0.0-ml-artifacts` |
| **Node.js 22** (optional) | only for frontend lint/build outside Docker | not needed for the Docker path |
| **Python 3.12** (optional) | only for notebooks / native ML service | not needed for the Docker path |

### Installation

**1. Clone the repository**

```bash
git clone https://github.com/tahaaitbaissi/industryguard.git
cd industryguard
```

**2. Get the trained CNN weights**

Weights are deliberately excluded from Git history. Download the Release asset
[`industryguard-ml-artifacts-v1.zip`](https://github.com/tahaaitbaissi/industryguard/releases/tag/v1.0.0-ml-artifacts)
and extract it at the repository root so that the checkpoint exists:

```text
ml/outputs/service/cnn.pt
```

**3. Build the backend JARs** (once, and after backend changes)

```powershell
# Windows
cd app\backend
.\mvnw.cmd -DskipTests package
cd ..\..
```

```bash
# Linux / macOS
cd app/backend
./mvnw -DskipTests package
cd ../..
```

**4. Start the complete stack**

From the repository root:

```bash
docker compose up -d --build
```

This builds and starts PostgreSQL 16, Kafka (KRaft), Keycloak 26, the ten domain services, the
gateway, the ML service, the Nginx frontend, the drift service and all supporting configuration.
Wait for the containers to become healthy:

```bash
docker compose ps
```

All 16 containers should report `healthy` (or `running` for the frontend). Useful commands:

```bash
docker compose logs -f gateway        # follow a service log
docker compose logs -f keycloak       # Keycloak startup / realm import
docker compose down                   # stop everything
docker compose down -v                # stop and wipe databases (fresh demo)
```

> **Note for existing Docker volumes:** `driftdb` is created by `app/docker/init/01-databases.sql`
> on a fresh PostgreSQL volume. If you reuse an older volume from before the drift service, create
> it once with `docker exec industryguard-postgres psql -U industryguard -d postgres -c "CREATE DATABASE driftdb;"`.

### Access points and demo accounts

| Entry point | URL | Notes |
|---|---|---|
| **Operator console** | <http://localhost:5173> | main application UI |
| **API gateway** | <http://localhost:9080> | `/api/v1/**`, also reached through the console proxy `/api/` |
| **Keycloak admin** | <http://localhost:8090> | local demo only: `admin` / `admin` |
| **ML service** | <http://localhost:8123> | `/health`, `/health/ready`, `/predict` |
| **PostgreSQL** | `localhost:5433` | user/password `industryguard` |
| **Kafka** | `localhost:9094` | KRaft single broker |
| **Drift service (direct)** | <http://localhost:9190> | host port mapped to `9090`; prefer gateway `/api/v1/drift` |

Demo accounts created by the imported Keycloak realm (`industryguard`):

| Email | Password | Role |
|---|---|---|
| `admin@industryguard.ma` | `Password123!` | `ADMIN` |
| `engineer@industryguard.ma` | `Password123!` | `ENGINEER` |

### Kubernetes deployment

The same images and workloads can run on Docker Desktop Kubernetes:

```powershell
# Prerequisites: backend JARs built (step 3 above) and ml/outputs/service/cnn.pt present
powershell -File app/k8s/build-images.ps1
powershell -File app/k8s/apply.ps1
powershell -File app/k8s/port-forward.ps1
```

Then open <http://localhost:30081>. Docker Desktop kind mode does not publish NodePorts on the host,
so `port-forward.ps1` forwards the frontend service; Nginx proxies `/api/` to `gateway:9080` inside
the cluster. See [`app/k8s/README.md`](app/k8s/README.md) for details, probes, realm ConfigMap and
cleanup (`delete.ps1`).

### Native development and tests

<details>
<summary><b>Backend tests, frontend dev server, native ML service and smoke script</b></summary>

**Backend integration tests** (PostgreSQL and Kafka via Testcontainers, WireMock for HTTP):

```powershell
cd app\backend
.\mvnw.cmd verify
```

Test coverage includes registry resolution, outbox relay retries, idempotent Kafka consumption,
poison-message dead-lettering, tenant isolation, work-order feedback, KPI aggregation, PSI drift
scenarios, Keycloak token validation and the Keycloak admin bridge.

**Frontend** (Node.js 22):

```powershell
cd app\frontend
npm install
npm run lint:design
npm run build
npm run dev          # http://localhost:5173
```

**Python ML service natively** (optional; Compose runs it in a container):

```powershell
cd ml
.venv\Scripts\python -m uvicorn ig4.service:app --port 8123
```

**Infrastructure only** (PostgreSQL + Kafka, without the app containers):

```powershell
docker compose -f app/docker/docker-compose.yml up -d postgres kafka
```

**Observability profile** (Prometheus on `:9091`, Grafana on `:3001`, `admin`/`admin`):

```powershell
docker compose -f app/docker/docker-compose.yml --profile observability up -d
```

</details>

## Usage and API examples

All requests go through the gateway on `http://localhost:9080` (or the console proxy on
`http://localhost:5173/api`). The full API reference and environment variable table live in
[`app/backend/README.md`](app/backend/README.md).

```bash
# 1. Sign in (Keycloak direct-access grant through identity-service)
curl -s -X POST http://localhost:9080/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@industryguard.ma","password":"Password123!"}'
# -> { accessToken, tokenType, expiresIn, userId, tenantId, role, fullName }

# 2. Call a protected endpoint with the token
curl -s http://localhost:9080/api/v1/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

Main endpoint groups:

| Group | Examples |
|---|---|
| Identity | `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `GET/POST /api/v1/users` (ADMIN) |
| Registry | `GET/POST /api/v1/sites`, `/api/v1/assets`, `/api/v1/sensors` |
| Telemetry | `POST/GET /api/v1/measurements`, `GET /api/v1/measurements/{id}/window`, `POST/GET /api/v1/predictions` |
| Alerting | `GET/POST /api/v1/rules`, `GET /api/v1/alerts`, `POST /api/v1/alerts/{id}/ack`, `/close` |
| Maintenance | `POST/GET /api/v1/work-orders`, `POST /api/v1/work-orders/{id}/start`, `/complete` |
| Models | `GET/POST /api/v1/models`, `GET /api/v1/models/production?name=…`, `POST /api/v1/models/{id}/promote` (ADMIN) |
| Reporting | `GET /api/v1/reports/summary` |
| Drift | `GET /api/v1/drift?assetId=…`, `GET /api/v1/drift/reports` |

> **Production model bootstrap:** predictions require a `PRODUCTION` version named
> `industryguard-cnn` in the caller's tenant. Register and promote one from the **Model registry**
> page (ADMIN), or run the smoke script which bootstraps it automatically.

### End-to-end smoke test

With the Compose stack running, run the scripted scenario (login, production model bootstrap, site,
asset, sensor, two measurements, real CNN prediction, rule, alert, acknowledgement, work order with
feedback, model promotion, KPI check):

```powershell
powershell -File app/backend/scripts/smoke.ps1
```

Expected final line: `SMOKE PASSED`. Add `-StopAfter` only for the native mode where the script
starts missing services itself.

## Verification

- **Backend:** `cd app/backend && ./mvnw verify` — 61 tests, 0 failures (Testcontainers PostgreSQL &
  Kafka, WireMock; Docker must be running).
- **Frontend:** `cd app/frontend && npm run lint:design && npm run build` — semantic-token lint and
  production build.
- **End-to-end:** `powershell -File app/backend/scripts/smoke.ps1` against the Compose stack.
- **Kubernetes manifests:** `kubectl kustomize app/k8s` renders the namespace resources.

## Documentation and deliverables

| Deliverable | Path |
|---|---|
| SoftwareX microservices article (PDF) | [`rapport-ms/IndustryGuard_Microservices_SoftwareX.pdf`](rapport-ms/IndustryGuard_Microservices_SoftwareX.pdf) |
| SoftwareX article source (LaTeX) | [`rapport-ms/report.tex`](rapport-ms/report.tex) |
| ML paper (classical vs deep study) | [`ml/paper2/IndustryGuard_Classical_vs_Deep.pdf`](ml/paper2/IndustryGuard_Classical_vs_Deep.pdf) |
| Defense guide (French) | [`ml/GUIDE_SOUTENANCE_IndustryGuard.pdf`](ml/GUIDE_SOUTENANCE_IndustryGuard.pdf) |
| Defense presentation (French Beamer) | [`ml/PRESENTATION_SOUTENANCE_DL.pdf`](ml/PRESENTATION_SOUTENANCE_DL.pdf) |
| Executed notebooks | [`ml/notebooks/`](ml/notebooks/) |
| Backend guide & API examples | [`app/backend/README.md`](app/backend/README.md) |
| Architecture dossiers | [`app/docs/architecture/`](app/docs/architecture/) |
| Architecture decision records | [`app/docs/adr/`](app/docs/adr/) |
| Design system | [`DESIGN.md`](DESIGN.md), [`docs/design-system/`](docs/design-system/) |

## Contributing

Contributions are welcome:

1. Fork the repository and create a feature branch (`feat/short-name` or `fix/short-name`).
2. Keep the build green: `./mvnw verify` for backend changes and
   `npm run lint:design && npm run build` for frontend changes.
3. Follow the project conventions described in [`DESIGN.md`](DESIGN.md), [`docs/design-system/`](docs/design-system/)
   and the ADRs under [`app/docs/adr/`](app/docs/adr/): one bounded context per service,
   tenant-scoped entities, no physical deletes, Flyway migrations, shared UI primitives and
   semantic tokens only.
4. Update the relevant README/ADR when behaviour or configuration changes.
5. Open a pull request with a clear description and test evidence.

## Contributors

- **Taha Ait Baissi** — maintainer, architecture, backend services, frontend, deployment
- **Mohamed Amine El Hezzam** — predictive-maintenance study and co-author
- **Khalil Boucetta** — predictive-maintenance study and co-author

## Contact

For questions, bug reports or support, open an issue on the repository:
<https://github.com/tahaaitbaissi/industryguard/issues>.

Maintainer: [@tahaaitbaissi](https://github.com/tahaaitbaissi)

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

## Acknowledgements

The authors thank EMSI Marrakech for supporting this work. The platform builds on open-source
software: Spring Boot, Spring Cloud Gateway, Keycloak, PostgreSQL, Apache Kafka, React, Vite,
Tailwind CSS, FastAPI, PyTorch and Nginx. The predictive-maintenance study motivating the platform
is included in [`ml/`](ml/); the Smart Factory platform of Tabbaa et al. (SoftwareX, 2026) is
acknowledged as related work in the microservices article.
