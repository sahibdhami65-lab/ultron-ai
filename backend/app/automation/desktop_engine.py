"""Desktop semantic UI automation & on-demand screen awareness engine."""
from __future__ import annotations

import importlib.util
import sys
from typing import Any


class DesktopAutomationEngine:
    """Safe, opt-in semantic UI automation wrapper with dry-run support."""

    def get_status(self) -> dict[str, Any]:
        is_win = sys.platform == "win32"
        pywinauto_ok = importlib.util.find_spec("pywinauto") is not None
        return {
            "status": "WORKING" if (is_win and pywinauto_ok) else "PARTIAL",
            "platform": sys.platform,
            "pywinauto_installed": pywinauto_ok,
            "dry_run_supported": True,
            "screen_capture_default": "off",
            "background_monitoring": False,
            "note": (
                "Semantic UI automation active."
                if (is_win and pywinauto_ok)
                else "Full UI control inspection requires Windows 10/11 with pywinauto installed. Dry-run preview works on all platforms."
            ),
        }

    def preview_action(self, app_id: str, action: str, target_control: str = "", text: str = "") -> dict[str, Any]:
        return {
            "dry_run": True,
            "executed": False,
            "app_id": app_id,
            "action": action,
            "target_control": target_control,
            "text_preview": text[:120],
            "message": f"[DRY RUN] Would perform '{action}' on '{target_control or app_id}' inside approved app '{app_id}'.",
        }


desktop_engine = DesktopAutomationEngine()
