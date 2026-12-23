$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

kubectl apply -k (Join-Path $root "app\k8s")
if ($LASTEXITCODE -ne 0) { throw "kubectl apply failed" }

Write-Host "Waiting for workloads..."
kubectl -n industryguard rollout status deployment/postgres --timeout=180s
kubectl -n industryguard rollout status deployment/kafka --timeout=180s
kubectl -n industryguard rollout status deployment/ml --timeout=180s
kubectl -n industryguard rollout status deployment/keycloak --timeout=240s
kubectl -n industryguard rollout status deployment/identity --timeout=180s
kubectl -n industryguard rollout status deployment/asset --timeout=180s
kubectl -n industryguard rollout status deployment/ingestion --timeout=180s
kubectl -n industryguard rollout status deployment/inference --timeout=180s
kubectl -n industryguard rollout status deployment/alert --timeout=180s
kubectl -n industryguard rollout status deployment/maintenance --timeout=180s
kubectl -n industryguard rollout status deployment/notification --timeout=180s
kubectl -n industryguard rollout status deployment/reporting --timeout=180s
kubectl -n industryguard rollout status deployment/model-registry --timeout=180s
kubectl -n industryguard rollout status deployment/drift --timeout=180s
kubectl -n industryguard rollout status deployment/gateway --timeout=180s
kubectl -n industryguard rollout status deployment/frontend --timeout=120s

kubectl -n industryguard get pods,svc
Write-Host ""
Write-Host "Docker Desktop kind mode does not publish NodePorts on localhost."
Write-Host "Run: powershell -File app/k8s/port-forward.ps1"
Write-Host "Then open http://localhost:30081"
