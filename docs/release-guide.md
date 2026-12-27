# Windows Release & Packaging Guide

Run these commands on a **Windows 10/11 64-bit** machine:

1. `.\scripts\setup.ps1`
2. `.\scripts\test.ps1`
3. `.\scripts\build.ps1` (compiles React production assets & PyInstaller backend sidecar)
4. `.\scripts\package.ps1` (builds NSIS installer + portable executable in `release/` and writes `checksums.txt`)
5. `.\scripts\verify-build.ps1`

Note: Unsigned Windows executables may trigger a SmartScreen warning; do not disable Windows Defender.
