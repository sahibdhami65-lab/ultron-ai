"""Standalone backend runner for development and PyInstaller packaging."""
from __future__ import annotations

import os
import sys
import uvicorn

# Import app directly so PyInstaller frozen executables resolve routes reliably
from app.config import get_settings
from app.main import app


def main() -> None:
    if getattr(sys, "frozen", False):
        # Ensure UTF-8 safe stdio even when console is suppressed on Windows
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")

    settings = get_settings()
    host = os.environ.get("ULTRON_HOST", settings.ultron_host)
    port = int(os.environ.get("ULTRON_PORT", settings.ultron_port))
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level=settings.ultron_log_level.lower(),
        access_log=False,
    )


if __name__ == "__main__":
    main()
