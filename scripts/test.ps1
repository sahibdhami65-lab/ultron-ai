# ULTRON AI Test Script
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"

Write-Host "Running backend pytest suite..." -ForegroundColor Cyan
Push-Location $Backend
& (Join-Path $Backend ".venv\Scripts\pytest.exe") -v
Pop-Location

Write-Host "Running frontend TypeScript check and build..." -ForegroundColor Cyan
Push-Location $Frontend
npm run typecheck
npm run build
Pop-Location

Write-Host "All checks passed." -ForegroundColor Green
