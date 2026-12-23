# IndustryGuard end-to-end smoke test.
#
# Brings up PostgreSQL and any service that is not already listening, starts a
# deterministic model stub if port 8123 is free, then exercises the public API through
# the gateway:
#   login -> site -> asset -> sensor -> measurement -> prediction -> rule -> alert -> ack
#
# Usage:
#   powershell -File app/backend/scripts/smoke.ps1
#   powershell -File app/backend/scripts/smoke.ps1 -StopAfter

[CmdletBinding()]
param(
    [switch]$StopAfter
)

$ErrorActionPreference = "Stop"

$platform = Split-Path -Parent $PSScriptRoot
$app = Split-Path -Parent $platform
$repo = Split-Path -Parent $app
$compose = Join-Path $platform "..\docker\docker-compose.yml"
$logs = Join-Path $platform "runlogs"
New-Item -ItemType Directory -Force -Path $logs | Out-Null

$gatewayPort = if ($env:GATEWAY_PORT) { $env:GATEWAY_PORT } else { 9080 }
$identityPort = if ($env:IDENTITY_PORT) { $env:IDENTITY_PORT } else { 9081 }
$assetPort = if ($env:ASSET_PORT) { $env:ASSET_PORT } else { 9082 }
$ingestionPort = if ($env:INGESTION_PORT) { $env:INGESTION_PORT } else { 9083 }
$inferencePort = if ($env:INFERENCE_PORT) { $env:INFERENCE_PORT } else { 9084 }
$alertPort = if ($env:ALERT_PORT) { $env:ALERT_PORT } else { 9085 }
$maintenancePort = if ($env:MAINTENANCE_PORT) { $env:MAINTENANCE_PORT } else { 9086 }
$reportingPort = if ($env:REPORTING_PORT) { $env:REPORTING_PORT } else { 9088 }
$modelRegistryPort = if ($env:MODEL_REGISTRY_PORT) { $env:MODEL_REGISTRY_PORT } else { 9089 }

$started = @()

function Ensure-Database {
    param([string]$Name)

    $exists = docker exec industryguard-postgres psql -U industryguard -d postgres `
        -tAc "SELECT 1 FROM pg_database WHERE datname='$Name'"
    if ($LASTEXITCODE -ne 0) {
        throw "Cannot query PostgreSQL; is Docker running?"
    }
    if (($exists | Out-String).Trim() -ne "1") {
        docker exec industryguard-postgres psql -U industryguard -d postgres `
            -c "CREATE DATABASE $Name" | Out-Null
        Write-Host "Created database $Name"
    }
}

function Ensure-Service {
    param([string]$Name, [int]$Port, [string]$Jar)

    $listening = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
    if ($listening) {
        Write-Host "$Name already listening on $Port"
        return
    }
    if (-not (Test-Path $Jar)) {
        throw "Missing $Jar. Run: ./mvnw -DskipTests package (from app/backend/)"
    }
    $process = Start-Process -FilePath "java" `
        -ArgumentList @("-jar", "`"$Jar`"") `
        -RedirectStandardOutput (Join-Path $logs "$Name.out.log") `
        -RedirectStandardError (Join-Path $logs "$Name.err.log") `
        -PassThru -WindowStyle Hidden
    $script:started += $process
    Write-Host "Started $Name (pid $($process.Id)) on $Port"
}

Write-Host "== PostgreSQL =="
docker compose -f $compose up -d postgres kafka | Out-Null
$health = ""
for ($i = 0; $i -lt 60; $i++) {
    $health = docker inspect --format "{{.State.Health.Status}}" industryguard-postgres 2>$null
    if ($health -eq "healthy") { break }
    Start-Sleep -Seconds 1
}
if ($health -ne "healthy") {
    throw "PostgreSQL did not become healthy (status: $health)."
}

Write-Host "== Kafka =="
$kafkaHealth = ""
for ($i = 0; $i -lt 90; $i++) {
    $kafkaHealth = docker inspect --format "{{.State.Health.Status}}" industryguard-kafka 2>$null
    if ($kafkaHealth -eq "healthy") { break }
    Start-Sleep -Seconds 1
}
if ($kafkaHealth -ne "healthy") {
    throw "Kafka did not become healthy (status: $kafkaHealth)."
}

foreach ($database in "identitydb", "assetdb", "ingestiondb", "inferencedb", "alertdb", "maintenancedb", "notificationdb", "modelregistrydb") {
    Ensure-Database $database
}

Ensure-Service "identity" $identityPort (Join-Path $platform "identity-service\target\identity-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "asset" $assetPort (Join-Path $platform "asset-service\target\asset-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "ingestion" $ingestionPort (Join-Path $platform "ingestion-service\target\ingestion-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "inference" $inferencePort (Join-Path $platform "inference-service\target\inference-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "alert" $alertPort (Join-Path $platform "alert-service\target\alert-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "maintenance" $maintenancePort (Join-Path $platform "maintenance-service\target\maintenance-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "reporting" $reportingPort (Join-Path $platform "reporting-service\target\reporting-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "model-registry" $modelRegistryPort (Join-Path $platform "model-registry-service\target\model-registry-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "gateway" $gatewayPort (Join-Path $platform "gateway\target\gateway-1.0.0-SNAPSHOT.jar")

Write-Host "== Waiting for health =="
$ports = @($gatewayPort, $identityPort, $assetPort, $ingestionPort, $inferencePort, $alertPort, $maintenancePort, $reportingPort, $modelRegistryPort)
$deadline = (Get-Date).AddSeconds(120)
$up = 0
while ((Get-Date) -lt $deadline) {
    $up = 0
    foreach ($port in $ports) {
        try {
            $response = Invoke-WebRequest -Uri "http://127.0.0.1:$port/actuator/health" `
                -TimeoutSec 1 -UseBasicParsing
            if ($response.StatusCode -eq 200) { $up++ }
        } catch {
        }
    }
    if ($up -eq $ports.Count) { break }
    Start-Sleep -Milliseconds 1500
}
if ($up -ne $ports.Count) {
    throw "Only $up/$($ports.Count) services became healthy. See app/backend/runlogs."
}

Write-Host "== Metrics =="
$metrics = Invoke-WebRequest -Uri "http://127.0.0.1:$gatewayPort/actuator/prometheus" `
    -TimeoutSec 5 -UseBasicParsing
if ($metrics.Content -notmatch "jvm_memory_used_bytes") {
    throw "Prometheus metrics are missing from the gateway."
}
Write-Host "metrics: jvm_memory_used_bytes present"

$mlListening = Get-NetTCPConnection -State Listen -LocalPort 8123 -ErrorAction SilentlyContinue
if (-not $mlListening) {
    Write-Host "== Starting the deterministic model stub on 8123 =="
    $python = Join-Path $repo "ml\.venv\Scripts\python.exe"
    if (-not (Test-Path $python)) {
        throw "Missing $python; create the Python environment first."
    }
    $ml = Start-Process -FilePath $python `
        -ArgumentList @("-m", "uvicorn", "stub_ml:app", "--app-dir",
            "`"$(Join-Path $platform 'scripts')`"", "--port", "8123", "--log-level", "warning") `
        -RedirectStandardOutput (Join-Path $logs "stub-ml.out.log") `
        -RedirectStandardError (Join-Path $logs "stub-ml.err.log") `
        -PassThru -WindowStyle Hidden
    $script:started += $ml
    for ($i = 0; $i -lt 30; $i++) {
        try {
            Invoke-WebRequest -Uri "http://127.0.0.1:8123/health" -TimeoutSec 1 -UseBasicParsing | Out-Null
            break
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
}

$gateway = "http://127.0.0.1:$gatewayPort"

try {
    Write-Host "== Login =="
    $login = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/auth/login" `
        -ContentType "application/json" `
        -Body '{"email":"admin@industryguard.ma","password":"Password123!"}'
    $headers = @{ Authorization = "Bearer $($login.accessToken)" }
    Write-Host "Logged in as $($login.fullName) ($($login.role))"

    Write-Host "== Production model bootstrap =="
    $modelStamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddHHmmss")
    $bootstrapModel = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/models" -Headers $headers `
        -ContentType "application/json" `
        -Body (@{
            name = "industryguard-cnn"
            version = "1.0.$modelStamp"
            artifactChecksum = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
            metrics = @{ macroF1 = 0.94; latencyP99Ms = 40.0 }
        } | ConvertTo-Json)
    $bootstrapPromoted = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/models/$($bootstrapModel.id)/promote" -Headers $headers
    if ($bootstrapPromoted.stage -ne "PRODUCTION") {
        throw "Production model bootstrap failed: $($bootstrapPromoted.stage)"
    }
    Write-Host "production model: $($bootstrapPromoted.name) $($bootstrapPromoted.version)"

    Write-Host "== Site, asset, sensor =="
    $suffix = Get-Date -Format "yyyyMMddHHmmss"
    $site = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/sites" -Headers $headers `
        -ContentType "application/json" `
        -Body (@{ name = "Casablanca plant $suffix"; country = "MA" } | ConvertTo-Json)
    Write-Host "site: $($site.id)"

    $asset = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/assets" -Headers $headers `
        -ContentType "application/json" `
        -Body (@{ siteId = $site.id; code = "PMP-$suffix"; name = "Feed pump"; category = "pump"; criticality = "HIGH" } | ConvertTo-Json)
    Write-Host "asset: $($asset.id)"

    $sensor = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/sensors" -Headers $headers `
        -ContentType "application/json" `
        -Body (@{ assetId = $asset.id; code = "VIB-$suffix"; kind = "vibration"; unit = "g"; samplingRateHz = 12000 } | ConvertTo-Json)
    Write-Host "sensor: $($sensor.id)"

    $now = (Get-Date).ToUniversalTime()
    $firstCapturedAt = $now.ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
    $secondCapturedAt = $now.AddSeconds(1).ToString("yyyy-MM-ddTHH:mm:ss.fffZ")

    Write-Host "== First measurement (discovers the model label) =="
    $measurementBody = @{
        sensorId = $sensor.id
        capturedAt = $firstCapturedAt
        window = @(0.1, 0.2, 0.3, 0.4, 0.5)
        samplingRateHz = 12000
    } | ConvertTo-Json -Depth 5
    $first = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/measurements" `
        -Headers $headers -ContentType "application/json" -Body $measurementBody
    if ($first.status -ne "PREDICTED") {
        throw "Measurement stayed $($first.status); the model stub is not reachable."
    }
    $label = $first.label
    Write-Host "measurement: $($first.id) label=$label"

    Write-Host "== Rule (threshold 1 on label $label) =="
    $rule = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/rules" -Headers $headers `
        -ContentType "application/json" `
        -Body (@{ name = "Demo bearing rule $suffix"; assetId = $asset.id; severity = "HIGH";
                   consecutiveThreshold = 1; anomalyLabel = $label } | ConvertTo-Json)
    Write-Host "rule: $($rule.id)"

    Write-Host "== Second measurement (triggers the alert) =="
    $secondBody = @{
        sensorId = $sensor.id
        capturedAt = $secondCapturedAt
        window = @(0.2, 0.3, 0.4, 0.5, 0.6)
        samplingRateHz = 12000
    } | ConvertTo-Json -Depth 5
    $second = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/measurements" `
        -Headers $headers -ContentType "application/json" -Body $secondBody
    Write-Host "measurement: $($second.id) label=$($second.label)"

    $alerts = @()
    $alert = $null
    for ($i = 0; $i -lt 40; $i++) {
        $alerts = Invoke-RestMethod -Method Get -Uri "$gateway/api/v1/alerts?status=OPEN" -Headers $headers
        $alert = $alerts | Where-Object { $_.assetId -eq $asset.id } | Select-Object -First 1
        if ($alert) { break }
        Start-Sleep -Milliseconds 500
    }
    if (-not $alert) {
        throw "No OPEN alert was created for asset $($asset.id)."
    }
    Write-Host "alert: $($alert.id) status=$($alert.status) severity=$($alert.severity)"
    if (-not $alert.faultClass -or $null -eq $alert.confidence -or -not $alert.slaDueAt) {
        throw "Alert triage telemetry is missing (faultClass/confidence/slaDueAt)."
    }
    Write-Host "alert telemetry: fault=$($alert.faultClass) confidence=$($alert.confidence) confirmations=$($alert.confirmations)"

    $acknowledged = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/alerts/$($alert.id)/ack" -Headers $headers
    if ($acknowledged.status -ne "ACKNOWLEDGED") {
        throw "Alert acknowledgement failed: $($acknowledged.status)"
    }
    Write-Host "ack: $($acknowledged.status)"

    Write-Host "== Work-order feedback =="
    $workOrderBody = @{
        alertId = $alert.id
        title = "Smoke work order"
        assignee = "smoke-tech"
        priority = "HIGH"
    } | ConvertTo-Json
    $workOrder = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/work-orders" `
        -Headers $headers -ContentType "application/json" -Body $workOrderBody
    $workOrderStarted = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/work-orders/$($workOrder.id)/start" -Headers $headers
    if ($workOrderStarted.status -ne "IN_PROGRESS") {
        throw "Work-order start failed: $($workOrderStarted.status)"
    }
    $completeBody = @{
        verdict = "CONFIRMED"
        rootCause = "Smoke root cause"
        confirmedLabel = $alert.faultClass
        notes = "Smoke feedback"
        spareParts = @(@{ sku = "SMOKE-01"; quantity = 1 })
    } | ConvertTo-Json -Depth 5
    $completed = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/work-orders/$($workOrder.id)/complete" `
        -Headers $headers -ContentType "application/json" -Body $completeBody
    if ($completed.status -ne "DONE" -or $completed.verdict -ne "CONFIRMED" -or $completed.spareParts.Count -ne 1) {
        throw "Work-order feedback was not persisted."
    }
    Write-Host "work order: $($completed.id) status=$($completed.status) verdict=$($completed.verdict)"

    Write-Host "== Model registry =="
    $stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddHHmmss")
    $modelBody = @{
        name = "smoke-cnn"
        version = "1.0.$stamp"
        artifactChecksum = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
        metrics = @{ macroF1 = 0.9; latencyP99Ms = 40.0 }
    } | ConvertTo-Json
    $model = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/models" `
        -Headers $headers -ContentType "application/json" -Body $modelBody
    $promoted = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/models/$($model.id)/promote" -Headers $headers
    if ($promoted.stage -ne "PRODUCTION") {
        throw "Model promotion failed: $($promoted.stage)"
    }
    Write-Host "model: $($promoted.name) $($promoted.version) stage=$($promoted.stage)"

    Write-Host "== KPI summary =="
    $summary = Invoke-RestMethod -Method Get -Uri "$gateway/api/v1/reports/summary" -Headers $headers
    if ($summary.assets -lt 1 -or $summary.completedWorkOrders -lt 1 -or $null -eq $summary.acknowledgementRate) {
        throw "KPI summary is incomplete."
    }
    Write-Host "kpi: assets=$($summary.assets) openAlerts=$($summary.openAlerts) completedWorkOrders=$($summary.completedWorkOrders) mttr=$($summary.meanTimeToRepairHours)"

    Write-Host "SMOKE PASSED"
} finally {
    if ($StopAfter) {
        foreach ($process in $started) {
            Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
            Write-Host "Stopped $($process.Id)"
        }
    }
}

exit 0
