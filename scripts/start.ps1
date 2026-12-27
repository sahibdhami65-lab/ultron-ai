# ULTRON AI Windows Start Script
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$PythonExe = Join-Path $Backend ".venv\Scripts\python.exe"

Write-Host "Starting ULTRON AI backend on http://127.0.0.1:8765 ..." -ForegroundColor Cyan
$BackendJob = Start-Process -FilePath $PythonExe -ArgumentList "run_backend.py" -WorkingDirectory $Backend -PassThru

Write-Host "Starting ULTRON AI frontend on http://127.0.0.1:5173 ..." -ForegroundColor Cyan
Push-Location $Frontend
try {
    npm run dev
} finally {
    Pop-Location
    if ($BackendJob -and -not $BackendJob.HasExited) {
        Stop-Process -Id $BackendJob.Id -Force
        Write-Host "Stopped backend process cleanly." -ForegroundColor Yellow
    }
}
