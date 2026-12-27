"""Approved application allowlist and safe launcher (Windows-first, cross-platform safe)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

import psutil
from sqlalchemy.orm import Session

from app.database.models import AppRegistryEntry
from app.permissions.manager import log_activity


def _is_windows() -> bool:
    return sys.platform == "win32"


def _resolve_executable(entry: AppRegistryEntry) -> Optional[str]:
    """Resolve an approved executable path strictly without shell evaluation."""
    candidate = entry.executable_win if _is_windows() else (entry.executable_alt or entry.executable_win)
    if not candidate:
        return None
    if candidate.startswith("ms-settings:"):
        return candidate if _is_windows() else None
    found = shutil.which(candidate)
    if found:
        return found
    p = Path(candidate)
    if p.is_absolute() and p.exists() and p.is_file():
        return str(p)
    return None


def _is_running(entry: AppRegistryEntry) -> bool:
    target_names = set()
    for exe in (entry.executable_win, entry.executable_alt):
        if exe and not exe.startswith("ms-settings:"):
            target_names.add(Path(exe).name.lower())
    if not target_names:
        return False
    try:
        for proc in psutil.process_iter(attrs=["name"]):
            name = (proc.info.get("name") or "").lower()
            if name in target_names:
                return True
    except Exception:
        return False
    return False


class AppController:
    """Manages allowlisted applications with validated subprocess invocation."""

    def __init__(self, db: Session):
        self.db = db

    def list_apps(self) -> list[dict]:
        entries = self.db.query(AppRegistryEntry).order_by(AppRegistryEntry.name.asc()).all()
        result = []
        for entry in entries:
            resolved = _resolve_executable(entry)
            installed = resolved is not None
            if entry.installed != installed:
                entry.installed = installed
            result.append(
                {
                    "id": entry.id,
                    "name": entry.name,
                    "category": entry.category,
                    "approved": entry.approved,
                    "installed": installed,
                    "running": _is_running(entry) if installed else False,
                    "is_user_added": entry.is_user_added,
                    "description": entry.description,
                    "executable_path": resolved,
                    "aliases": json.loads(entry.aliases_json or "[]"),
                }
            )
        self.db.commit()
        return result

    def find_by_alias(self, query: str) -> Optional[AppRegistryEntry]:
        q = query.strip().lower()
        for entry in self.db.query(AppRegistryEntry).all():
            if entry.id.lower() == q or entry.name.lower() == q:
                return entry
            aliases = [a.lower() for a in json.loads(entry.aliases_json or "[]")]
            if q in aliases or any(a in q for a in aliases if len(a) >= 4):
                return entry
        return None

    def register_app(
        self,
        name: str,
        executable_path: str,
        category: str = "user",
        aliases: Optional[list[str]] = None,
        description: str = "",
    ) -> AppRegistryEntry:
        clean_id = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-") or "custom-app"
        if self.db.get(AppRegistryEntry, clean_id):
            raise ValueError(f"Application '{clean_id}' already exists in registry.")
        # Reject shell metacharacters
        if any(ch in executable_path for ch in [";", "&", "|", "`", "$", "\n", "\r"]):
            raise ValueError("Executable path contains disallowed shell characters.")
        entry = AppRegistryEntry(
            id=clean_id,
            name=name.strip(),
            category=category.strip() or "user",
            executable_win=executable_path.strip() if _is_windows() else "",
            executable_alt=executable_path.strip() if not _is_windows() else "",
            aliases_json=json.dumps(aliases or [name.strip().lower()]),
            approved=True,
            installed=bool(shutil.which(executable_path) or Path(executable_path).exists()),
            is_user_added=True,
            description=description.strip(),
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        log_activity(self.db, "apps", "app_registered", f"Registered approved app '{entry.name}'.", "success")
        return entry

    def open_app(self, app_id: str) -> dict:
        entry = self.db.get(AppRegistryEntry, app_id) or self.find_by_alias(app_id)
        if not entry:
            return {
                "success": False,
                "app_id": app_id,
                "action": "open",
                "status": "not_found",
                "message": f"Application '{app_id}' is not in the approved allowlist.",
            }
        if not entry.approved:
            log_activity(self.db, "apps", "open_blocked", f"Blocked unapproved app '{entry.name}'.", "warning", "blocked")
            return {
                "success": False,
                "app_id": entry.id,
                "action": "open",
                "status": "blocked",
                "message": f"Application '{entry.name}' is not currently approved.",
            }

        resolved = _resolve_executable(entry)
        if not resolved:
            note = (
                None
                if _is_windows()
                else f"Running on {sys.platform}: Windows executable '{entry.executable_win}' is unavailable in this environment."
            )
            log_activity(
                self.db,
                "apps",
                "open_missing",
                f"Executable not installed for '{entry.name}'.",
                "warning",
                "not_installed",
            )
            return {
                "success": False,
                "app_id": entry.id,
                "action": "open",
                "status": "not_installed",
                "message": f"'{entry.name}' is approved, but its executable was not found on this machine.",
                "platform_note": note,
            }

        try:
            if _is_windows() and resolved.startswith("ms-settings:"):
                os.startfile(resolved)  # type: ignore[attr-defined]
                pid = None
            else:
                proc = subprocess.Popen(
                    [resolved],
                    shell=False,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    close_fds=(not _is_windows()),
                )
                pid = proc.pid
            log_activity(self.db, "apps", "open_app", f"Launched '{entry.name}' (pid={pid}).", "success")
            return {
                "success": True,
                "app_id": entry.id,
                "action": "open",
                "status": "launched",
                "message": f"Launched {entry.name}.",
                "pid": pid,
            }
        except Exception as exc:
            log_activity(self.db, "apps", "open_failed", f"Failed to launch '{entry.name}': {exc}", "error", "error")
            return {
                "success": False,
                "app_id": entry.id,
                "action": "open",
                "status": "error",
                "message": f"Failed to launch {entry.name}: {exc}",
            }

    def focus_app(self, app_id: str) -> dict:
        entry = self.db.get(AppRegistryEntry, app_id) or self.find_by_alias(app_id)
        if not entry:
            return {"success": False, "app_id": app_id, "action": "focus", "status": "not_found", "message": "App not in allowlist."}
        if not _is_windows():
            return {
                "success": False,
                "app_id": entry.id,
                "action": "focus",
                "status": "unsupported_platform",
                "message": f"Window focusing requires Windows (pywinauto). Current platform: {sys.platform}.",
                "platform_note": "Supported natively on Windows 10/11 when pywinauto is installed.",
            }
        try:
            from pywinauto import Application  # type: ignore

            exe_name = Path(entry.executable_win).name
            app = Application(backend="uia").connect(path=exe_name)
            win = app.top_window()
            win.restore()
            win.set_focus()
            log_activity(self.db, "apps", "focus_app", f"Focused '{entry.name}'.", "success")
            return {"success": True, "app_id": entry.id, "action": "focus", "status": "focused", "message": f"Focused {entry.name}."}
        except ImportError:
            return {
                "success": False,
                "app_id": entry.id,
                "action": "focus",
                "status": "missing_dependency",
                "message": "Install optional dependency 'pywinauto' to focus Windows application windows.",
            }
        except Exception as exc:
            return {"success": False, "app_id": entry.id, "action": "focus", "status": "error", "message": str(exc)}

    def close_app(self, app_id: str, confirm: bool = False) -> dict:
        entry = self.db.get(AppRegistryEntry, app_id) or self.find_by_alias(app_id)
        if not entry:
            return {"success": False, "app_id": app_id, "action": "close", "status": "not_found", "message": "App not in allowlist."}
        if not confirm:
            return {
                "success": False,
                "app_id": entry.id,
                "action": "close",
                "status": "confirmation_required",
                "message": f"Explicit confirmation is required before closing '{entry.name}' to protect unsaved work.",
            }
        target_name = Path(entry.executable_win if _is_windows() else entry.executable_alt).name.lower()
        closed = 0
        for proc in psutil.process_iter(attrs=["pid", "name"]):
            if (proc.info.get("name") or "").lower() == target_name:
                try:
                    proc.terminate()
                    closed += 1
                except Exception:
                    pass
        if closed > 0:
            log_activity(self.db, "apps", "close_app", f"Sent terminate signal to {closed} process(es) of '{entry.name}'.", "warning")
            return {"success": True, "app_id": entry.id, "action": "close", "status": "closed", "message": f"Closed {entry.name} ({closed} process(es))."}
        return {"success": False, "app_id": entry.id, "action": "close", "status": "not_running", "message": f"{entry.name} is not currently running."}
