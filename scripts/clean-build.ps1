# ULTRON AI Clean Build Artifacts (Preserves user data and SQLite DB)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Paths = @(
    "frontend\dist",
    "backend\build",
    "backend\dist",
    "desktop\dist"
)
foreach ($rel in $Paths) {
    $full = Join-Path $Root $rel
    if (Test-Path $full) {
        Remove-Item -Path $full -Recurse -Force
        Write-Host "Removed $full" -ForegroundColor Yellow
    }
}
Write-Host "Clean complete. User database and workspace were preserved." -ForegroundColor Green
