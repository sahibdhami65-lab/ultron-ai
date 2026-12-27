"""FastAPI entrypoint for ULTRON AI backend."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.agents.assistant_engine import get_active_provider_name
from app.api.routes import router as api_v1_router
from app.config import get_settings
from app.database.db import get_session_factory, init_db
from app.database.seed import seed_database
from app.monitoring.system import collect_system_status
from app.services.emergency_stop import emergency_stop
from app.utils.logging import configure_logging


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.ensure_directories()
    logger = configure_logging(settings.ultron_log_level, settings.data_dir_path / "logs")
    logger.info("Starting %s v%s on %s:%s", settings.app_name, settings.app_version, settings.ultron_host, settings.ultron_port)
    init_db()
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield
    logger.info("Shutting down %s backend cleanly.", settings.app_name)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ULTRON AI Local Backend",
        description="Security-first local Windows personal AI assistant API.",
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def global_exception_handler(_request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={"error": "Internal Server Error", "detail": str(exc), "code": "INTERNAL_ERROR"},
        )

    app.include_router(api_v1_router)

    @app.get("/")
    def root():
        return {"app": settings.app_name, "version": settings.app_version, "docs": "/docs", "health": "/api/v1/health"}

    @app.websocket("/ws/telemetry")
    async def ws_telemetry(websocket: WebSocket):
        await websocket.accept()
        SessionLocal = get_session_factory()
        try:
            while True:
                db = SessionLocal()
                try:
                    provider = get_active_provider_name(db)
                finally:
                    db.close()
                payload = collect_system_status(
                    ai_provider=provider,
                    ai_provider_status="ready" if provider in ("offline", "mock") else "configured",
                    emergency_stop_active=emergency_stop.is_active,
                )
                payload["timestamp"] = payload["timestamp"].isoformat()
                await websocket.send_json({"type": "telemetry", "data": payload})
                await asyncio.sleep(2.5)
        except WebSocketDisconnect:
            pass

    return app


app = create_app()
