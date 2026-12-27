# ULTRON AI — Windows Personal AI Assistant

Local-first, security-hardened personal desktop AI assistant built with **FastAPI + SQLite + React + TypeScript + Tailwind CSS + Electron**.

## Architecture Overview

- **Backend (`backend/`)**: Python 3.12, FastAPI, SQLAlchemy, SQLite, Pydantic v2, WebSockets, `psutil`
- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Lucide React, Recharts
- **Desktop Wrapper (`desktop/`)**: Electron + `electron-builder` (spawns and terminates the local backend automatically)
- **Packaging (`scripts/`)**: PowerShell scripts for Windows 10/11 setup, start, testing, PyInstaller bundling, and installer generation

## Quick Start (Windows 10/11 PowerShell)

```powershell
# 1. Setup environment and dependencies
.\scripts\setup.ps1

# 2. Launch backend + dashboard
.\scripts\start.ps1

# 3. Run automated tests
.\scripts\test.ps1

# 4. Build Windows backend executable & installer (must run on Windows)
.\scripts\build.ps1
.\scripts\package.ps1
```

## Security Design

- Localhost-only binding (`127.0.0.1:8765`)
- No arbitrary shell execution tool (permanently restricted Level 3)
- Strict application allowlist with `shell=False`
- Canonical path resolution with traversal protection
- Explicit confirmation required before closing apps, modifying files, or sending messages
- Heuristic prompt-injection guard
- Secret redaction filter in logs
- Global **Emergency Stop** button cancelling active/queued tasks immediately

## Documentation

- [Architecture](docs/architecture.md)
- [Installation](docs/installation.md)
- [User Guide](docs/user-guide.md)
- [Permissions](docs/permissions.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Release Guide](docs/release-guide.md)
- [Development Status](DEVELOPMENT_STATUS.md)
- [Build Report](BUILD_REPORT.md)
