$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
kubectl delete -k (Join-Path $root "app\k8s") --ignore-not-found
