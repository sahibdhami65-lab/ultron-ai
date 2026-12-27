# ULTRON AI v1.0.0 — Installation Guide (Beginner-Friendly)

## System Requirements
- **OS:** Windows 10 64-bit (22H2+) or Windows 11 64-bit
- **RAM:** 8 GB minimum (16 GB recommended)
- **Storage:** ~500 MB free disk space (more if installing optional local AI models)
- **GPU:** Optional (works on CPU; NVIDIA RTX 2050 4 GB VRAM or better recommended for local LLMs)

## Option A — Installing with `ULTRON-Setup.exe` (Recommended)
1. Double-click `release\installer\ULTRON-Setup.exe`.
2. If Windows SmartScreen appears, verify the file came from your own build (unsigned builds trigger SmartScreen by default — do **not** disable Windows Defender).
3. Choose an installation folder (per-user install, no Administrator rights required).
4. Optionally enable **Create Desktop Shortcut** and **Start Menu Shortcut**.
5. Click **Install** and then **Finish** to launch ULTRON AI.

## Option B — Running the Portable Version (`ULTRON.exe`)
1. Copy `release\portable\ULTRON.exe` to any folder you own (e.g., `Desktop\ULTRON`).
2. Double-click `ULTRON.exe`.
3. User data (SQLite DB, settings, workspace, logs) is stored automatically under `%APPDATA%\ULTRON AI\data`.

## First-Launch Setup & Offline Use
- Basic commands (`Open Notepad`, `Launch Calculator`, `System status`, `Search files`, `Run Study Mode`) work **offline** with zero configuration.
- For natural-language local AI chat:
  1. Install [Ollama](https://ollama.com) or [LM Studio](https://lmstudio.ai).
  2. Download a compact model (e.g. `llama3.2:3b` for 4 GB VRAM).
  3. Open **Settings** in ULTRON AI, select `ollama` or `lmstudio`, and click **Test Connection**.

## Uninstallation
- **Installer version:** Open **Windows Settings → Apps → Installed Apps → ULTRON AI → Uninstall**.
- **Portable version:** Delete `ULTRON.exe`. To remove saved data, delete `%APPDATA%\ULTRON AI`.

## Rebuilding from Source (Windows 10/11)
```powershell
.\scripts\setup.ps1
.\scripts\build.ps1
.\scripts\package.ps1
.\scripts\verify-build.ps1
```
Or push this repository to GitHub and run the **Build ULTRON AI Windows Executable** workflow in the **Actions** tab (`.github/workflows/build-windows.yml`).
