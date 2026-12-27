# ULTRON AI v1.0.0 — Release Notes

## Highlights
- Local-first FastAPI backend with SQLite persistence and WebSocket live telemetry (`psutil`).
- Futuristic dark-glass React + TypeScript interface with animated crimson **ULTRON Core** and **12 navigation pages**.
- Offline deterministic command engine (no internet or LLM required for core commands).
- Support for local AI servers (**Ollama**, **LM Studio**) and optional official **Gemini** API.
- Security-first architecture: Level 0–3 permissions, permanently locked arbitrary shell execution, path-traversal protection, prompt-injection guard, secret redaction in logs, and global **Emergency Stop**.
- Electron desktop wrapper with auto-managed FastAPI sidecar, original multi-resolution `ultron.ico`, and clean Windows process shutdown (`taskkill /T /F`).

## Known Limitations
- **Unsigned build:** Executables built with the provided scripts are unsigned (do not disable Windows Defender/SmartScreen).
- **Mock adapters:** Email/Teams/Calendar integrations currently use local mock adapters (`MOCK`).
- **Native Windows packaging:** Not compiled in this Linux container; run `.\scripts\build.ps1 && .\scripts\package.ps1` on Windows or trigger `.github/workflows/build-windows.yml` on GitHub Actions.
