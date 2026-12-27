# Installation Guide (Windows 10/11)

1. Install **Python 3.11 or 3.12** (check "Add Python to PATH").
2. Install **Node.js 20 LTS or 22 LTS**.
3. Open PowerShell inside the `ultron-ai` folder and run:
   ```powershell
   .\scripts\setup.ps1
   ```
4. Launch ULTRON AI:
   ```powershell
   .\scripts\start.ps1
   ```
5. (Optional) To connect a local LLM on 16 GB RAM / RTX 2050 (4 GB VRAM), install [Ollama](https://ollama.com) or [LM Studio](https://lmstudio.ai) and pull a small quantized model (e.g., `llama3.2:3b` or `qwen2.5:3b`). No models are downloaded automatically by ULTRON AI.
