"""Configuration management for ULTRON AI backend."""
from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def _default_data_dir() -> Path:
    if os.environ.get("ULTRON_DATA_DIR"):
        return Path(os.environ["ULTRON_DATA_DIR"]).expanduser().resolve()
    if _is_frozen():
        if sys.platform == "win32":
            base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        else:
            base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        return base / "ULTRON AI" / "data"
    return Path(__file__).resolve().parent.parent / "data"


BACKEND_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DATA_DIR = _default_data_dir()


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "ULTRON AI"
    app_version: str = "1.0.0"
    ultron_env: str = Field(default="development")
    ultron_host: str = Field(default="127.0.0.1")
    ultron_port: int = Field(default=8765)
    ultron_log_level: str = Field(default="INFO")
    ultron_cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173,http://localhost:8765,http://127.0.0.1:8765,app://."
    )
    ultron_api_token: str = Field(default="")

    # Storage paths
    ultron_data_dir: str = Field(default=str(DEFAULT_DATA_DIR))
    ultron_db_path: str = Field(default=str(DEFAULT_DATA_DIR / "ultron.db"))
    ultron_workspace_dir: str = Field(default=str(DEFAULT_DATA_DIR / "workspace"))

    # AI provider defaults
    ultron_ai_provider: str = Field(default="offline")
    ultron_ai_timeout_seconds: int = Field(default=30, ge=3, le=300)
    ultron_ai_max_steps: int = Field(default=6, ge=1, le=20)
    ultron_ai_temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    ultron_ai_context_length: int = Field(default=4096, ge=512, le=131072)

    # Local AI endpoints
    ollama_base_url: str = Field(default="http://127.0.0.1:11434")
    ollama_model: str = Field(default="llama3.2:3b")
    lmstudio_base_url: str = Field(default="http://127.0.0.1:1234/v1")
    lmstudio_model: str = Field(default="local-model")

    # Optional cloud API key (never logged or returned to frontend)
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-2.0-flash")

    # Privacy & feature defaults
    ultron_voice_enabled: bool = Field(default=False)
    ultron_screen_awareness_enabled: bool = Field(default=False)
    ultron_memory_enabled: bool = Field(default=True)
    ultron_retention_days: int = Field(default=30, ge=1, le=3650)

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ultron_cors_origins.split(",") if o.strip()]

    @property
    def data_dir_path(self) -> Path:
        p = Path(self.ultron_data_dir)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        return p

    @property
    def db_file_path(self) -> Path:
        p = Path(self.ultron_db_path)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        return p

    @property
    def workspace_dir_path(self) -> Path:
        p = Path(self.ultron_workspace_dir)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        return p

    @property
    def sqlite_url(self) -> str:
        return f"sqlite:///{self.db_file_path}"

    def ensure_directories(self) -> None:
        self.data_dir_path.mkdir(parents=True, exist_ok=True)
        self.db_file_path.parent.mkdir(parents=True, exist_ok=True)
        self.workspace_dir_path.mkdir(parents=True, exist_ok=True)
        (self.data_dir_path / "logs").mkdir(parents=True, exist_ok=True)
        (self.data_dir_path / "screenshots").mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    # Respect explicit env override for tests
    if os.environ.get("ULTRON_DB_PATH"):
        settings.ultron_db_path = os.environ["ULTRON_DB_PATH"]
    if os.environ.get("ULTRON_WORKSPACE_DIR"):
        settings.ultron_workspace_dir = os.environ["ULTRON_WORKSPACE_DIR"]
    settings.ensure_directories()
    return settings
