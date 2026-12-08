# IndustryGuard on Docker Desktop Kubernetes

The app runs as one namespace (`industryguard`) with PostgreSQL, Kafka, a deterministic ML
stub, the ten Spring Boot services, the gateway and the Nginx-served frontend.

## Prerequisites

- Docker Desktop with **Kubernetes enabled**. This workspace enabled it with:
  `KubernetesEnabled=true`, mode `kind`; `kubectl get nodes` must show
  `desktop-control-plane Ready`.
- Backend JARs built: `cd app/backend && ./mvnw -DskipTests package`.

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
| `ml` | FastAPI stub, explicit demo only; replace with the trained model image |
| ten Spring services | readiness/liveness on actuator, 1 replica each |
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

## Production gaps

This is a local Kubernetes deployment, not a production platform. Before production:
replace the Secret with External Secrets/Sealed Secrets, use a managed Postgres/Kafka,
set resource requests from measurements, add HPA/PDB, NetworkPolicy, TLS ingress, image
digests, and replace the ML stub with the trained artifact.
