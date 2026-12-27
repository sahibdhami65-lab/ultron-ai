# Architecture & Technology Evaluation

## Desktop Framework Selection: Electron vs Tauri vs PySide6

| Criterion | Electron (Selected) | Tauri | PySide6 |
|---|---|---|---|
| Glassmorphism / Framer Motion UI | Excellent | Excellent | Limited |
| Windows 10/11 Compatibility | Very High | High (WebView2) | High |
| Beginner-friendly Packaging | High (`electron-builder`) | Medium (Rust toolchain) | High (PyInstaller) |
| Local Python Sidecar Integration | Straightforward | Medium | Native |
| Free & Open Source | Yes | Yes | Yes (LGPL) |

**Decision**: **Electron** wrapping the production React/Vite frontend and managing the PyInstaller-packaged FastAPI backend sidecar.

## Request & Security Pipeline

```
User Command -> Normalization -> Emergency Stop Check -> Prompt Injection Guard
             -> Memory Context -> AI Provider (Offline/Ollama/LM Studio/Gemini/Mock)
             -> Pydantic StructuredPlan -> Permission Manager -> Safe Tool Execution -> SQLite Audit Log
```
