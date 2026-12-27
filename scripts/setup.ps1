# ULTRON AI Windows Setup Script (PowerShell)
$ErrorActionPreference = "Stop"
Write-Host "=== ULTRON AI Setup ===" -ForegroundColor Cyan

# Check Python
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python 3.11+ is required. Install from https://www.python.org/"
}
python --version

# Check Node.js
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    throw "Node.js 18+ is required. Install from https://nodejs.org/"
}
node --version

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"

# Copy .env if missing
if (-not (Test-Path (Join-Path $Root ".env"))) {
    Copy-Item (Join-Path $Root ".env.example") (Join-Path $Root ".env")
    Write-Host "Created .env from .env.example" -ForegroundColor Green
}

# Backend virtual environment
$Venv = Join-Path $Backend ".venv"
if (-not (Test-Path $Venv)) {
    python -m venv $Venv
}
& (Join-Path $Venv "Scripts\pip.exe") install --upgrade pip
& (Join-Path $Venv "Scripts\pip.exe") install -r (Join-Path $Backend "requirements.txt")

# Frontend dependencies
Push-Location $Frontend
npm install
Pop-Location

Write-Host "Setup complete! Run .\scripts\start.ps1 to launch ULTRON AI." -ForegroundColor Green
