"""Emergency stop controller and active task cancellation registry."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Dict

from sqlalchemy.orm import Session

from app.database.models import Task
from app.permissions.manager import log_activity


class EmergencyStopController:
    """Thread/async-safe emergency stop coordinator."""

    def __init__(self) -> None:
        self._active: bool = False
        self._running_tasks: Dict[str, asyncio.Task] = {}
        self._stopped_subsystems: list[str] = []

    @property
    def is_active(self) -> bool:
        return self._active

    def register_task(self, task_id: str, task: asyncio.Task) -> None:
        self._running_tasks[task_id] = task

    def unregister_task(self, task_id: str) -> None:
        self._running_tasks.pop(task_id, None)

    def trigger(self, db: Session) -> dict:
        self._active = True
        cancelled_count = 0

        for task_id, async_task in list(self._running_tasks.items()):
            if not async_task.done():
                async_task.cancel()
                cancelled_count += 1
        self._running_tasks.clear()

        # Cancel any queued/running tasks in SQLite
        active_db_tasks = (
            db.query(Task)
            .filter(Task.status.in_(["pending", "running", "waiting_approval"]))
            .all()
        )
        for t in active_db_tasks:
            t.status = "cancelled"
            t.error_message = "Cancelled by Emergency Stop."
            cancelled_count += 1
        db.commit()

        self._stopped_subsystems = [
            "task_queue",
            "desktop_automation",
            "screen_capture",
            "microphone_capture",
            "speech_synthesis",
        ]

        log_activity(
            db,
            category="security",
            action="emergency_stop",
            details=f"Emergency stop triggered. Cancelled {cancelled_count} task(s).",
            level="error",
            status="stopped",
        )

        return {
            "active": True,
            "cancelled_tasks": cancelled_count,
            "stopped_subsystems": self._stopped_subsystems,
            "message": f"Emergency stop engaged. {cancelled_count} active/queued task(s) cancelled. Automation halted.",
            "timestamp": datetime.now(timezone.utc),
        }

    def reset(self, db: Session) -> dict:
        self._active = False
        self._stopped_subsystems = []
        log_activity(
            db,
            category="security",
            action="emergency_stop_reset",
            details="Emergency stop cleared by user.",
            level="info",
            status="ok",
        )
        return {
            "active": False,
            "message": "Emergency stop cleared. Normal operations resumed.",
            "timestamp": datetime.now(timezone.utc),
        }


emergency_stop = EmergencyStopController()
