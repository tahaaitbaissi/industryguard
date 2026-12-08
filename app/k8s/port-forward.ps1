$ErrorActionPreference = "Stop"

Write-Host "Frontend: http://localhost:30081"
Write-Host "API calls are proxied through the frontend container to the gateway service."
Write-Host "Press Ctrl+C to stop."
kubectl -n industryguard port-forward --address 127.0.0.1 svc/frontend 30081:80
