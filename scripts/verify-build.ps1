# ULTRON AI Build Verification Script
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Release = Join-Path $Root "release"
$Dist = Join-Path $Root "frontend\dist\index.html"

if (-not (Test-Path $Dist)) {
    throw "Frontend production build missing: $Dist"
}
Write-Host "OK: Frontend production build found." -ForegroundColor Green

$BackendExe = Join-Path $Root "backend\dist\ultron-backend\ultron-backend.exe"
if (Test-Path $BackendExe) {
    Write-Host "OK: Backend executable found: $BackendExe" -ForegroundColor Green
} else {
    Write-Host "INFO: Backend executable not built yet (run .\scripts\build.ps1 on Windows)." -ForegroundColor Yellow
}

if (Test-Path $Release) {
    Get-ChildItem -Path $Release -File | Format-Table Name, Length
}
