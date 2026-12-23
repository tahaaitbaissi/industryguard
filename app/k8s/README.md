# IndustryGuard on Docker Desktop Kubernetes

The app runs as one namespace (`industryguard`) with PostgreSQL, Kafka, Keycloak (OIDC
identity provider with the `industryguard` realm imported from a ConfigMap), the real CNN
ML service, the eleven Spring Boot services, the gateway and the Nginx-served frontend.

## Prerequisites

- Docker Desktop with **Kubernetes enabled**. This workspace enabled it with:
  `KubernetesEnabled=true`, mode `kind`; `kubectl get nodes` must show
  `desktop-control-plane Ready`.
- Backend JARs built: `cd app/backend && ./mvnw -DskipTests package`.
- All services validate Keycloak access tokens against
  `KEYCLOAK_JWK_SET_URI` (`http://keycloak:8090/realms/industryguard/protocol/openid-connect/certs`)
  from the ConfigMap; identity-service is a stateless Keycloak bridge (no database).
- The trained checkpoint at `ml/outputs/service/cnn.pt`. Weights are **not** committed:
  extract `industryguard-ml-artifacts-v1.zip` from the GitHub Release
  `v1.0.0-ml-artifacts` into `ml/` (or copy your local checkpoint). `build-images.ps1`
  copies that file into the `industryguard/ml:1.0.0` image at build time — the artifact
  never enters Git history.

## Build and deploy

```powershell
powershell -File app/k8s/build-images.ps1
powershell -File app/k8s/apply.ps1
```

Open the local entry point:

```powershell
powershell -File app/k8s/port-forward.ps1
```

Then open <http://localhost:30081>. Docker Desktop's kind provisioner does not publish
NodePorts on the host, so the script forwards the frontend Service; Nginx proxies `/api/`
to the gateway Service. The gateway remains reachable inside the cluster at
`gateway:9080` and via its NodePort 30080 definition for environments that publish it.

Demo login: `admin@industryguard.ma` / `Password123!`.

## What is deployed

| Workload | Notes |
|---|---|
| `postgres` | 16-alpine, 2Gi PVC, init ConfigMap creates one DB per service |
| `kafka` | KRaft single broker, internal service `kafka:9092` |
| `keycloak` | Keycloak 26 dev mode, realm `industryguard` imported, port 8090 (`keycloak:8090`); demo users `admin@industryguard.ma` / `engineer@industryguard.ma` (`Password123!`) |
| `ml` | Real FastAPI + PyTorch CNN (`industryguard/ml:1.0.0`), weights copied into the image at build time; readiness/liveness probe `/health/ready` returns 503 until the checkpoint is loaded |
| eleven Spring services | readiness/liveness on actuator, 1 replica each (includes `drift`) |
| `gateway` | NodePort 30080 |
| `frontend` | Nginx, proxies `/api/` to the gateway, NodePort 30081 |

The frontend is built with an empty `VITE_API_URL`, so API calls are same-origin and Nginx
proxies them to `gateway:9080`. This avoids CORS and keeps the browser pointed at one
host.

## Delete

```powershell
powershell -File app/k8s/delete.ps1
```

The PostgreSQL PVC is retained by the namespace delete; remove it explicitly if a clean
database is required.

If the PostgreSQL PVC predates `driftdb`, the init script does not rerun on the existing
volume. Create the database once before deploying the drift service:

```powershell
kubectl -n industryguard exec deployment/postgres -- psql -U industryguard -d postgres -c "CREATE DATABASE driftdb;"
```

Or delete the PVC/namespace for a fresh database.

## Production gaps

This is a local Kubernetes deployment, not a production platform. Before production:
replace the Secret with External Secrets/Sealed Secrets, use a managed Postgres/Kafka,
set resource requests from measurements, add HPA/PDB, NetworkPolicy, TLS ingress and
image digests. The real CNN image is the same artifact used by Compose; promotion of a
model version in the registry is metadata only until per-version artifacts are stored
(see ADR-0002).
