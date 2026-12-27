"""Seed initial approved applications, permissions, workflows, and workspace data."""
from __future__ import annotations

import json
import uuid
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import (
    ActivityLog,
    AppRegistryEntry,
    AuthorizedFolder,
    IntegrationSetting,
    MemoryEntry,
    Permission,
    UserPreference,
    Workflow,
    WorkflowStep,
)


DEFAULT_APPS = [
    {
        "id": "notepad",
        "name": "Notepad",
        "category": "productivity",
        "executable_win": "notepad.exe",
        "executable_alt": "gedit",
        "aliases": ["notepad", "notes", "text editor", "editor"],
        "description": "Windows Notepad text editor for quick notes and drafts.",
    },
    {
        "id": "calculator",
        "name": "Calculator",
        "category": "utility",
        "executable_win": "calc.exe",
        "executable_alt": "gnome-calculator",
        "aliases": ["calculator", "calc", "math"],
        "description": "Windows Calculator for quick calculations.",
    },
    {
        "id": "explorer",
        "name": "File Explorer",
        "category": "system",
        "executable_win": "explorer.exe",
        "executable_alt": "nautilus",
        "aliases": ["explorer", "file explorer", "files", "folders"],
        "description": "Windows File Explorer for browsing authorized directories.",
    },
    {
        "id": "edge",
        "name": "Microsoft Edge",
        "category": "browser",
        "executable_win": "msedge.exe",
        "executable_alt": "microsoft-edge",
        "aliases": ["edge", "microsoft edge", "browser", "web browser"],
        "description": "Microsoft Edge web browser.",
    },
    {
        "id": "chrome",
        "name": "Google Chrome",
        "category": "browser",
        "executable_win": "chrome.exe",
        "executable_alt": "google-chrome",
        "aliases": ["chrome", "google chrome"],
        "description": "Google Chrome web browser (if installed).",
    },
    {
        "id": "paint",
        "name": "Paint",
        "category": "creative",
        "executable_win": "mspaint.exe",
        "executable_alt": "pinta",
        "aliases": ["paint", "mspaint", "drawing"],
        "description": "Windows Paint image editor.",
    },
    {
        "id": "settings",
        "name": "Windows Settings",
        "category": "system",
        "executable_win": "ms-settings:",
        "executable_alt": "gnome-control-center",
        "aliases": ["settings", "windows settings", "system settings"],
        "description": "Windows Settings panel (read/launch only).",
    },
]

DEFAULT_PERMISSIONS = [
    ("app_launch", "approved_apps", 1, "approved", "persistent", "Launch approved applications from the registry allowlist."),
    ("app_interaction", "approved_apps", 2, "pending", "session", "Inspect or interact with controls inside approved windows."),
    ("file_read", "workspace", 0, "approved", "persistent", "Read and search files inside the authorized ULTRON workspace."),
    ("file_modify", "workspace", 2, "pending", "session", "Create folders, copy, move, or rename files after confirmation."),
    ("screen_share", "on_demand", 2, "pending", "once", "Capture user-approved screen region on explicit request only."),
    ("microphone", "push_to_talk", 2, "pending", "session", "Use microphone only during explicit push-to-talk activation."),
    ("browser_automation", "approved_sites", 2, "pending", "session", "Automate approved browser tasks with explicit confirmation."),
    ("messaging", "external_send", 2, "pending", "once", "Draft freely; require explicit confirmation before sending any message."),
    ("calendar_access", "read_events", 1, "approved", "session", "Read upcoming calendar events for meeting preparation."),
    ("meeting_participation", "assisted", 2, "pending", "once", "Assist with meetings with explicit activation and disclosure."),
    ("shell_execution", "arbitrary_shell", 3, "revoked", "persistent", "RESTRICTED: Arbitrary shell command execution is permanently disabled."),
]

DEFAULT_WORKFLOWS = [
    {
        "id": "wf-study-mode",
        "name": "Study Mode",
        "description": "Opens approved browser and Notepad, then prepares a study note checklist.",
        "required_permissions": ["app_launch", "file_read"],
        "expected_result": "Browser and Notepad launched with study checklist summary.",
        "steps": [
            (1, "open_app", "edge", {}, "Open approved web browser."),
            (2, "open_app", "notepad", {}, "Open Notepad for study notes."),
            (3, "create_note", "study-session.md", {"title": "Study Session Checklist"}, "Prepare study note template in workspace."),
            (4, "notify", "dashboard", {"message": "Study Mode ready. Stay focused."}, "Display task checklist confirmation."),
        ],
    },
    {
        "id": "wf-gaming-prep",
        "name": "Gaming Preparation",
        "description": "Displays live system resource telemetry and checks available RAM/GPU headroom.",
        "required_permissions": ["file_read"],
        "expected_result": "System telemetry snapshot reported.",
        "steps": [
            (1, "system_snapshot", "all", {}, "Capture CPU, RAM, disk, and GPU usage."),
            (2, "notify", "dashboard", {"message": "Gaming preparation telemetry ready."}, "Report readiness summary."),
        ],
    },
    {
        "id": "wf-doc-organize",
        "name": "Document Organization",
        "description": "Scans approved workspace files and proposes organization categories without modifying files.",
        "required_permissions": ["file_read"],
        "expected_result": "Categorized dry-run file organization plan awaiting approval.",
        "steps": [
            (1, "scan_workspace", "workspace", {}, "Search approved workspace directory."),
            (2, "suggest_categories", "workspace", {}, "Group files by extension category (dry-run proposal)."),
            (3, "notify", "dashboard", {"message": "Review proposed file organization before applying."}, "Present proposal for user approval."),
        ],
    },
]

DEFAULT_INTEGRATIONS = [
    ("int-ollama", "Ollama", True, "WORKING", {"base_url": "http://127.0.0.1:11434"}),
    ("int-lmstudio", "LM Studio", False, "WORKING", {"base_url": "http://127.0.0.1:1234/v1"}),
    ("int-gemini", "Google Gemini", False, "PARTIAL", {"note": "Requires GEMINI_API_KEY in .env"}),
    ("int-gmail", "Gmail", False, "MOCK", {"note": "Mock draft/send adapter; configure OAuth for live mail"}),
    ("int-outlook", "Outlook", False, "MOCK", {"note": "Mock adapter; official Microsoft Graph OAuth planned"}),
    ("int-gcal", "Google Calendar", True, "MOCK", {"note": "Sample calendar events served by local mock adapter"}),
    ("int-meet", "Google Meet", False, "PLANNED", {"note": "Meeting preparation supported; autonomous join not implemented"}),
    ("int-teams", "Microsoft Teams", False, "PLANNED", {"note": "Meeting preparation supported; autonomous join not implemented"}),
]


def seed_database(db: Session) -> None:
    """Idempotently seed initial data into SQLite."""
    settings = get_settings()
    settings.ensure_directories()

    # Seed approved apps
    for app_data in DEFAULT_APPS:
        if not db.get(AppRegistryEntry, app_data["id"]):
            db.add(
                AppRegistryEntry(
                    id=app_data["id"],
                    name=app_data["name"],
                    category=app_data["category"],
                    executable_win=app_data["executable_win"],
                    executable_alt=app_data["executable_alt"],
                    aliases_json=json.dumps(app_data["aliases"]),
                    approved=True,
                    installed=False,
                    is_user_added=False,
                    description=app_data["description"],
                )
            )

    # Seed permissions
    for cat, target, level, status, scope, desc in DEFAULT_PERMISSIONS:
        perm_id = f"perm-{cat}"
        if not db.get(Permission, perm_id):
            db.add(
                Permission(
                    id=perm_id,
                    category=cat,
                    target=target,
                    level=level,
                    status=status,
                    scope=scope,
                    description=desc,
                )
            )

    # Seed default authorized workspace folder
    ws_path = str(settings.workspace_dir_path)
    existing_ws = db.query(AuthorizedFolder).filter(AuthorizedFolder.path == ws_path).first()
    if not existing_ws:
        db.add(
            AuthorizedFolder(
                id="folder-workspace",
                label="ULTRON Workspace",
                path=ws_path,
                access_level="read_write",
                approved=True,
            )
        )

    # Seed workflows
    for wf in DEFAULT_WORKFLOWS:
        if not db.get(Workflow, wf["id"]):
            db.add(
                Workflow(
                    id=wf["id"],
                    name=wf["name"],
                    description=wf["description"],
                    enabled=True,
                    required_permissions_json=json.dumps(wf["required_permissions"]),
                    expected_result=wf["expected_result"],
                )
            )
            for order, action, target, params, desc in wf["steps"]:
                db.add(
                    WorkflowStep(
                        id=f"{wf['id']}-s{order}",
                        workflow_id=wf["id"],
                        step_order=order,
                        action=action,
                        target=target,
                        parameters_json=json.dumps(params),
                        description=desc,
                    )
                )

    # Seed integrations
    for int_id, name, enabled, status, cfg in DEFAULT_INTEGRATIONS:
        if not db.get(IntegrationSetting, int_id):
            db.add(
                IntegrationSetting(
                    id=int_id,
                    name=name,
                    enabled=enabled,
                    status=status,
                    config_json=json.dumps(cfg),
                )
            )

    # Seed default preferences
    default_prefs = {
        "theme": "ultron-crimson",
        "reduced_motion": False,
        "performance_mode": False,
        "first_run_complete": False,
        "active_provider": settings.ultron_ai_provider,
        "voice_rate": 1.0,
        "memory_enabled": settings.ultron_memory_enabled,
        "retention_days": settings.ultron_retention_days,
    }
    for k, v in default_prefs.items():
        if not db.get(UserPreference, k):
            db.add(UserPreference(key=k, value_json=json.dumps(v)))

    # Seed one sample approved memory
    if db.query(MemoryEntry).count() == 0:
        db.add(
            MemoryEntry(
                id="mem-welcome",
                category="preference",
                key="assistant_mode",
                value="Concise, security-first local desktop assistance",
                approved=True,
                source="system",
            )
        )

    # Seed workspace welcome file
    welcome_file = settings.workspace_dir_path / "WELCOME.md"
    if not welcome_file.exists():
        welcome_file.write_text(
            "# ULTRON AI Workspace\n\n"
            "This is the default approved directory for ULTRON AI file operations.\n"
            "Additional folders (Desktop, Documents, Downloads) require explicit user authorization.\n",
            encoding="utf-8",
        )

    if db.query(ActivityLog).count() == 0:
        db.add(
            ActivityLog(
                id=f"log-{uuid.uuid4().hex[:10]}",
                level="info",
                category="system",
                action="system_initialized",
                details="ULTRON AI database initialized with default allowlist and security policies.",
                status="ok",
            )
        )

    db.commit()
