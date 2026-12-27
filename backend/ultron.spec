# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for ULTRON AI FastAPI backend sidecar (onedir recommended)."""
from pathlib import Path

block_cipher = None
backend_root = Path(SPECPATH)
icon_path = backend_root.parent / "desktop" / "assets" / "ultron.ico"

hidden_imports = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "fastapi",
    "starlette",
    "pydantic",
    "pydantic_settings",
    "sqlalchemy.dialects.sqlite",
    "psutil",
    "httpx",
    "websockets",
    "dotenv",
    "app.main",
    "app.config",
    "app.api.routes",
    "app.agents.assistant_engine",
    "app.automation.desktop_engine",
    "app.database.db",
    "app.database.models",
    "app.database.seed",
    "app.integrations.mock_adapters",
    "app.models.schemas",
    "app.monitoring.system",
    "app.permissions.manager",
    "app.providers.ai_providers",
    "app.services.emergency_stop",
    "app.speech.service",
    "app.tools.app_controller",
    "app.tools.file_manager",
    "app.utils.logging",
    "app.workflows.engine",
]

a = Analysis(
    [str(backend_root / "run_backend.py")],
    pathex=[str(backend_root)],
    binaries=[],
    datas=[],
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "pytest_asyncio", "tkinter", "matplotlib"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ultron-backend",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=str(icon_path) if icon_path.exists() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ultron-backend",
)
