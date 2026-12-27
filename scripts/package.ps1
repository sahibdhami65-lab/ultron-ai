# ULTRON AI Windows Executable & Installer Packaging Script (Run on Windows 10/11 64-bit)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Desktop = Join-Path $Root "desktop"
$Release = Join-Path $Root "release"

New-Item -ItemType Directory -Force -Path (Join-Path $Release "portable") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Release "installer") | Out-Null

Push-Location $Desktop
npm install
npm run build:win
Pop-Location

# Generate SHA-256 checksums for all generated .exe files
$Checksums = Join-Path $Release "checksums.txt"
$Lines = @()
Get-ChildItem -Path $Release -Filter "*.exe" -Recurse | ForEach-Object {
    $hash = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash
    $rel = $_.FullName.Substring($Release.Length + 1)
    $Lines += "$hash  $rel  ($($_.Length) bytes)"
}
$Lines | Out-File -FilePath $Checksums -Encoding ascii

Write-Host "Packaging complete. Artifacts and checksums written to $Release" -ForegroundColor Green
