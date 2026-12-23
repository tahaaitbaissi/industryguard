# Docker Desktop Kubernetes build/apply helpers.
#
# Build the backend JARs first:
#   cd app/backend && ./mvnw -DskipTests package
#
# Then:
#   powershell -File app/k8s/build-images.ps1
#   powershell -File app/k8s/apply.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$backend = Join-Path $root "app\backend"
$frontend = Join-Path $root "app\frontend"
$k8s = Join-Path $root "app\k8s"

$services = @(
    @{ name = "identity-service"; dir = "identity-service" },
    @{ name = "asset-service"; dir = "asset-service" },
    @{ name = "ingestion-service"; dir = "ingestion-service" },
    @{ name = "inference-service"; dir = "inference-service" },
    @{ name = "alert-service"; dir = "alert-service" },
    @{ name = "maintenance-service"; dir = "maintenance-service" },
    @{ name = "notification-service"; dir = "notification-service" },
    @{ name = "reporting-service"; dir = "reporting-service" },
    @{ name = "model-registry-service"; dir = "model-registry-service" },
    @{ name = "drift-service"; dir = "drift-service" },
    @{ name = "gateway"; dir = "gateway" }
)

foreach ($service in $services) {
    $jar = "target/$($service.name)-1.0.0-SNAPSHOT.jar"
    Write-Host "==> $($service.name)"
    docker build -f "$backend\Dockerfile" --build-arg "JAR_FILE=$($service.dir)/$jar" `
        -t "industryguard/$($service.name):1.0.0" $backend
    if ($LASTEXITCODE -ne 0) { throw "Docker build failed for $($service.name)" }
}

Write-Host "==> frontend"
docker build -f "$frontend\Dockerfile" -t "industryguard/frontend:1.0.0" $root
if ($LASTEXITCODE -ne 0) { throw "Docker build failed for frontend" }

Write-Host "==> ml (real CNN)"
$weights = Join-Path $root "ml\outputs\service\cnn.pt"
if (-not (Test-Path $weights)) {
    throw "Missing $weights. Extract industryguard-ml-artifacts-v1.zip from GitHub Release v1.0.0-ml-artifacts into ml/ first."
}
docker build -f "$root\ml\Dockerfile" -t "industryguard/ml:1.0.0" "$root\ml"
if ($LASTEXITCODE -ne 0) { throw "Docker build failed for ml" }

Write-Host "Images built. Apply with: powershell -File app/k8s/apply.ps1"
