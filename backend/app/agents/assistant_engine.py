"""Modular assistant orchestration pipeline."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import Conversation, MemoryEntry, Message, Task, UserPreference
from app.integrations.mock_adapters import create_message_draft, get_mock_calendar_events
from app.monitoring.system import collect_system_status
from app.permissions.manager import PermissionManager, detect_prompt_injection, log_activity
from app.providers.ai_providers import get_provider
from app.services.emergency_stop import emergency_stop
from app.tools.app_controller import AppController
from app.tools.file_manager import SafeFileManager
from app.workflows.engine import run_workflow


def get_active_provider_name(db: Session) -> str:
    pref = db.get(UserPreference, "active_provider")
    if pref:
        try:
            return str(json.loads(pref.value_json))
        except Exception:
            pass
    return get_settings().ultron_ai_provider


async def process_chat_command(
    db: Session,
    user_text: str,
    conversation_id: Optional[str] = None,
    provider_override: Optional[str] = None,
    dry_run: bool = False,
) -> dict:
    """Execute the full ULTRON AI pipeline with security checks and structured planning."""
    now = datetime.now(timezone.utc)
    if not conversation_id:
        conversation_id = f"conv-{uuid.uuid4().hex[:10]}"
    conv = db.get(Conversation, conversation_id)
    if not conv:
        conv = Conversation(id=conversation_id, title=user_text[:48])
        db.add(conv)
        db.commit()

    # Record user message
    db.add(
        Message(
            id=f"msg-{uuid.uuid4().hex[:10]}",
            conversation_id=conversation_id,
            role="user",
            content=user_text,
        )
    )
    db.commit()

    provider_name = provider_override or get_active_provider_name(db)

    # Guard 1: Emergency stop
    if emergency_stop.is_active:
        reply = "Emergency Stop is currently active. No actions were executed. Clear Emergency Stop to resume."
        msg_id = _save_assistant_message(db, conversation_id, reply, provider_name, "blocked_emergency_stop")
        return {
            "conversation_id": conversation_id,
            "message_id": msg_id,
            "reply": reply,
            "provider": provider_name,
            "intent": "blocked_emergency_stop",
            "plan": None,
            "task_id": None,
            "requires_approval": False,
            "status": "stopped",
            "created_at": now,
        }

    # Guard 2: Prompt injection protection
    if detect_prompt_injection(user_text):
        log_activity(db, "security", "prompt_injection_blocked", f"Blocked potential injection: {user_text[:120]}", "warning", "blocked")
        reply = "Security policy blocked this request: external or user prompts cannot override permissions, disable safeguards, or execute arbitrary shell commands."
        msg_id = _save_assistant_message(db, conversation_id, reply, provider_name, "security_blocked")
        return {
            "conversation_id": conversation_id,
            "message_id": msg_id,
            "reply": reply,
            "provider": provider_name,
            "intent": "security_blocked",
            "plan": None,
            "task_id": None,
            "requires_approval": False,
            "status": "blocked",
            "created_at": now,
        }

    # Retrieve approved memory context (if enabled)
    memories = db.query(MemoryEntry).filter(MemoryEntry.approved.is_(True)).limit(5).all()
    context = "; ".join(f"{m.key}: {m.value}" for m in memories)

    # Plan via selected AI provider
    provider = get_provider(provider_name)
    plan, reply = await provider.generate_plan(user_text, context=context)

    # Permission validation
    perm_mgr = PermissionManager(db)
    task_id: Optional[str] = None
    requires_approval = plan.requires_approval

    if plan.permission_category:
        allowed, reason, _ = perm_mgr.check(plan.permission_category)
        if not allowed and not dry_run and plan.intent not in ("draft_message",):
            requires_approval = True
            reply = f"{plan.explanation}\nPermission required: {reason}"
            msg_id = _save_assistant_message(db, conversation_id, reply, provider_name, plan.intent)
            return {
                "conversation_id": conversation_id,
                "message_id": msg_id,
                "reply": reply,
                "provider": provider_name,
                "intent": plan.intent,
                "plan": plan,
                "task_id": None,
                "requires_approval": True,
                "status": "waiting_approval",
                "created_at": now,
            }

    # Execute approved structured tool
    if dry_run and plan.intent not in ("chat", "help"):
        reply = f"[DRY RUN] Would execute '{plan.intent}' on target '{plan.target}'. {plan.explanation}"
    elif plan.intent == "open_application":
        res = AppController(db).open_app(plan.target)
        reply = res["message"]
        if res.get("platform_note"):
            reply += f" ({res['platform_note']})"
        task_id = _record_task(db, f"Open {plan.target}", plan.intent, "completed" if res["success"] else "failed", res)
    elif plan.intent == "focus_application":
        res = AppController(db).focus_app(plan.target)
        reply = res["message"]
        task_id = _record_task(db, f"Focus {plan.target}", plan.intent, "completed" if res["success"] else "failed", res)
    elif plan.intent == "close_application":
        res = AppController(db).close_app(plan.target, confirm=False)
        reply = res["message"]
        requires_approval = True
    elif plan.intent == "system_status":
        snap = collect_system_status(provider_name, "active", emergency_stop.is_active)
        reply = (
            f"System Telemetry — CPU: {snap['cpu_percent']}% ({snap['cpu_count']} cores), "
            f"RAM: {snap['ram_percent']}% ({snap['ram_used_gb']}/{snap['ram_total_gb']} GB, {snap['ram_available_gb']} GB free), "
            f"Disk: {snap['disk_percent']}%, Processes: {snap['running_processes']}."
        )
        if snap.get("gpu_info"):
            reply += f" GPU: {snap['gpu_info']}."
    elif plan.intent == "search_files":
        files = SafeFileManager(db).search(query=plan.arguments.get("query", ""), limit=20)
        names = ", ".join(f["name"] for f in files[:10]) or "No files found."
        reply = f"Authorized workspace contains {len(files)} item(s): {names}"
    elif plan.intent == "draft_message":
        draft = create_message_draft(
            db,
            channel="email",
            recipient="recipient@example.com",
            subject="Draft from ULTRON AI",
            body=f"Draft generated from request: {user_text}",
        )
        reply = f"Created draft '{draft.id}' for review in the Communications tab. Explicit approval is required before sending."
        requires_approval = True
    elif plan.intent == "calendar_events":
        events = get_mock_calendar_events()
        summary = "; ".join(f"{e['title']} ({e['platform']})" for e in events)
        reply = f"Upcoming meetings [MOCK]: {summary}"
    elif plan.intent == "run_workflow":
        res = run_workflow(db, plan.target, dry_run=bool(plan.arguments.get("dry_run", False)))
        reply = res["message"]
        task_id = res.get("task_id")

    msg_id = _save_assistant_message(db, conversation_id, reply, provider_name, plan.intent)
    return {
        "conversation_id": conversation_id,
        "message_id": msg_id,
        "reply": reply,
        "provider": provider_name,
        "intent": plan.intent,
        "plan": plan,
        "task_id": task_id,
        "requires_approval": requires_approval,
        "status": "ok",
        "created_at": now,
    }


def _save_assistant_message(db: Session, conversation_id: str, content: str, provider: str, intent: str) -> str:
    msg_id = f"msg-{uuid.uuid4().hex[:10]}"
    db.add(
        Message(
            id=msg_id,
            conversation_id=conversation_id,
            role="assistant",
            content=content,
            provider=provider,
            intent=intent,
        )
    )
    db.commit()
    return msg_id


def _record_task(db: Session, title: str, intent: str, status: str, result: dict) -> str:
    tid = f"task-{uuid.uuid4().hex[:10]}"
    db.add(
        Task(
            id=tid,
            title=title,
            intent=intent,
            status=status,
            progress=100 if status == "completed" else 0,
            result_json=json.dumps(result, default=str),
        )
    )
    db.commit()
    return tid
