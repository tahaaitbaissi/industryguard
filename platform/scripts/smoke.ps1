# IndustryGuard end-to-end smoke test.
#
# Brings up PostgreSQL and any service that is not already listening, then exercises the
# public API through the gateway: login, site, asset, sensor, prediction (503 until the
# Python model runs) and anonymous rejection.
#
# Usage:
#   powershell -File platform/scripts/smoke.ps1
#   powershell -File platform/scripts/smoke.ps1 -StopAfter

[CmdletBinding()]
param(
    [switch]$StopAfter
)

$ErrorActionPreference = "Stop"

$platform = Split-Path -Parent $PSScriptRoot
$compose = Join-Path $platform "..\docker\platform\docker-compose.yml"
$logs = Join-Path $platform "runlogs"
New-Item -ItemType Directory -Force -Path $logs | Out-Null

$gatewayPort = if ($env:GATEWAY_PORT) { $env:GATEWAY_PORT } else { 9080 }
$identityPort = if ($env:IDENTITY_PORT) { $env:IDENTITY_PORT } else { 9081 }
$assetPort = if ($env:ASSET_PORT) { $env:ASSET_PORT } else { 9082 }
$inferencePort = if ($env:INFERENCE_PORT) { $env:INFERENCE_PORT } else { 9084 }

$started = @()

function Ensure-Service {
    param([string]$Name, [int]$Port, [string]$Jar)

    $listening = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
    if ($listening) {
        Write-Host "$Name already listening on $Port"
        return
    }
    if (-not (Test-Path $Jar)) {
        throw "Missing $Jar. Run: ./mvnw -f platform/pom.xml -DskipTests package"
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
docker compose -f $compose up -d | Out-Null

Ensure-Service "identity" $identityPort (Join-Path $platform "identity-service\target\identity-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "asset" $assetPort (Join-Path $platform "asset-service\target\asset-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "inference" $inferencePort (Join-Path $platform "inference-service\target\inference-service-1.0.0-SNAPSHOT.jar")
Ensure-Service "gateway" $gatewayPort (Join-Path $platform "gateway\target\gateway-1.0.0-SNAPSHOT.jar")

Write-Host "== Waiting for health =="
$ports = @($gatewayPort, $identityPort, $assetPort, $inferencePort)
$deadline = (Get-Date).AddSeconds(120)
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
    throw "Only $up/$($ports.Count) services became healthy. See platform/runlogs."
}

$gateway = "http://127.0.0.1:$gatewayPort"

try {
    Write-Host "== Login =="
    $login = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/auth/login" `
        -ContentType "application/json" `
        -Body '{"email":"admin@industryguard.ma","password":"Password123!"}'
    $headers = @{ Authorization = "Bearer $($login.accessToken)" }
    Write-Host "Logged in as $($login.fullName) ($($login.role))"

    Write-Host "== Tenant, site, asset, sensor =="
    $suffix = Get-Date -Format "yyyyMMddHHmmss"
    $me = Invoke-RestMethod -Method Get -Uri "$gateway/api/v1/auth/me" -Headers $headers
    Write-Host "me: $($me.email)"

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

    Write-Host "== Prediction =="
    try {
        $prediction = Invoke-RestMethod -Method Post -Uri "$gateway/api/v1/predictions" -Headers $headers `
            -ContentType "application/json" `
            -Body (@{ assetId = $asset.id; window = @(0.1, 0.2, 0.3, 0.4) } | ConvertTo-Json)
        Write-Host "prediction: $($prediction.label) confidence=$($prediction.confidence)"
    } catch {
        $status = [int]$_.Exception.Response.StatusCode
        if ($status -eq 503) {
            Write-Host "prediction: 503 - Python model not running (expected)"
        } else {
            throw
        }
    }

    Write-Host "== Anonymous rejection =="
    try {
        Invoke-RestMethod -Method Get -Uri "$gateway/api/v1/assets" | Out-Null
        throw "Anonymous request unexpectedly succeeded"
    } catch {
        $status = [int]$_.Exception.Response.StatusCode
        if ($status -ne 401) { throw }
        Write-Host "anonymous: 401 (expected)"
    }

    Write-Host "SMOKE PASSED"
} finally {
    if ($StopAfter) {
        foreach ($process in $started) {
            Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
            Write-Host "Stopped $($process.Id)"
        }
    }
}
