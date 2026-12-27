# ULTRON AI Production Build Script (Run on Windows 10/11 64-bit)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Desktop = Join-Path $Root "desktop"
$Renderer = Join-Path $Desktop "renderer"

Write-Host "1/3 Building React production bundle..." -ForegroundColor Cyan
Push-Location $Frontend
npm run typecheck
npm run build
Pop-Location

Write-Host "Copying production frontend to desktop\renderer..." -ForegroundColor Cyan
if (Test-Path $Renderer) { Remove-Item -Path $Renderer -Recurse -Force }
Copy-Item -Path (Join-Path $Frontend "dist") -Destination $Renderer -Recurse

Write-Host "2/3 Packaging FastAPI backend with PyInstaller (ultron.spec)..." -ForegroundColor Cyan
Push-Location $Backend
& (Join-Path $Backend ".venv\Scripts\pip.exe") install pyinstaller
& (Join-Path $Backend ".venv\Scripts\pyinstaller.exe") --noconfirm ultron.spec
Pop-Location

Write-Host "3/3 Production build ready. Run .\scripts\package.ps1 to generate ULTRON.exe and ULTRON-Setup.exe." -ForegroundColor Green
