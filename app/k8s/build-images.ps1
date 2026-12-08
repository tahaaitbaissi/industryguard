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

Write-Host "==> ml stub"
docker build -f "$k8s\ml-stub\Dockerfile" -t "industryguard/ml-stub:1.0.0" $root
if ($LASTEXITCODE -ne 0) { throw "Docker build failed for ml-stub" }

Write-Host "Images built. Apply with: powershell -File app/k8s/apply.ps1"
