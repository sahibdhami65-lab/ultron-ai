"""FastAPI v1 REST API routes for ULTRON AI."""
from __future__ import annotations

import json
import sys
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.agents.assistant_engine import get_active_provider_name, process_chat_command
from app.automation.desktop_engine import desktop_engine
from app.config import get_settings
from app.database.db import get_db
from app.database.models import (
    ActivityLog,
    Conversation,
    IntegrationSetting,
    MemoryEntry,
    Message,
    MessageDraft,
    Task,
    UserPreference,
    Workflow,
    WorkflowStep,
)
from app.integrations.mock_adapters import (
    create_message_draft,
    get_mock_calendar_events,
    send_message_draft,
)
from app.models.schemas import (
    ActivityLogResponse,
    AppActionRequest,
    AppActionResponse,
    AppInfo,
    AppRegisterRequest,
    CalendarEvent,
    ChatRequest,
    ChatResponse,
    EmergencyStopResponse,
    FileOperationRequest,
    FileSearchResponseItem,
    FolderAuthorizeRequest,
    HealthResponse,
    MemoryCreateRequest,
    MemoryResponse,
    MessageDraftRequest,
    MessageDraftResponse,
    MessageSendRequest,
    PermissionDecisionRequest,
    PermissionItem,
    ProviderTestRequest,
    SystemStatusResponse,
    TaskCreateRequest,
    TaskResponse,
    WorkflowCreateRequest,
    WorkflowResponse,
    WorkflowRunRequest,
)
from app.monitoring.system import collect_system_status
from app.permissions.manager import PermissionManager, log_activity
from app.providers.ai_providers import get_provider
from app.services.emergency_stop import emergency_stop
from app.speech.service import speech_service
from app.tools.app_controller import AppController
from app.tools.file_manager import SafeFileManager
from app.workflows.engine import run_workflow

router = APIRouter(prefix="/api/v1")


def _task_to_response(t: Task) -> TaskResponse:
    return TaskResponse(
        id=t.id,
        title=t.title,
        intent=t.intent,
        status=t.status,
        progress=t.progress,
        plan=json.loads(t.plan_json or "[]"),
        result=json.loads(t.result_json or "{}"),
        error_message=t.error_message,
        created_at=t.created_at,
        updated_at=t.updated_at,
    )


def _workflow_to_response(wf: Workflow) -> WorkflowResponse:
    return WorkflowResponse(
        id=wf.id,
        name=wf.name,
        description=wf.description,
        enabled=wf.enabled,
        required_permissions=json.loads(wf.required_permissions_json or "[]"),
        expected_result=wf.expected_result,
        last_run_at=wf.last_run_at,
        last_status=wf.last_status,
        steps=[
            {
                "step_order": s.step_order,
                "action": s.action,
                "target": s.target,
                "parameters": json.loads(s.parameters_json or "{}"),
                "description": s.description,
            }
            for s in wf.steps
        ],
    )


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)):
    settings = get_settings()
    try:
        db.query(UserPreference).limit(1).all()
        db_status = "connected"
    except Exception as exc:
        db_status = f"error: {exc}"
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        version=settings.app_version,
        platform=sys.platform,
        environment=settings.ultron_env,
        database=db_status,
        emergency_stop_active=emergency_stop.is_active,
        active_provider=get_active_provider_name(db),
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/system/status", response_model=SystemStatusResponse, tags=["System"])
def system_status(db: Session = Depends(get_db)):
    provider_name = get_active_provider_name(db)
    return collect_system_status(
        ai_provider=provider_name,
        ai_provider_status="ready" if provider_name in ("offline", "mock") else "configured",
        emergency_stop_active=emergency_stop.is_active,
    )


@router.get("/system/capabilities", tags=["System"])
def system_capabilities():
    return {
        "speech": speech_service.get_status(),
        "desktop_automation": desktop_engine.get_status(),
        "feature_matrix": {
            "backend_api": "WORKING",
            "system_monitoring": "WORKING",
            "offline_parser": "WORKING",
            "permission_manager": "WORKING",
            "emergency_stop": "WORKING",
            "safe_file_manager": "WORKING",
            "workflow_engine": "WORKING",
            "memory_sqlite": "WORKING",
            "ollama_lmstudio": "WORKING",
            "gemini_cloud": "PARTIAL",
            "windows_app_launch": "PARTIAL" if sys.platform != "win32" else "WORKING",
            "desktop_ui_automation": desktop_engine.get_status()["status"],
            "voice_stt_tts": speech_service.get_status()["status"],
            "screen_awareness": "PARTIAL",
            "communications": "MOCK",
            "calendar_meetings": "MOCK",
            "windows_exe_packaging": "BLOCKED" if sys.platform != "win32" else "WORKING",
        },
    }


# --- Applications ---
@router.get("/apps", response_model=list[AppInfo], tags=["Applications"])
def list_apps(db: Session = Depends(get_db)):
    return AppController(db).list_apps()


@router.post("/apps/register", response_model=AppInfo, tags=["Applications"])
def register_app(req: AppRegisterRequest, db: Session = Depends(get_db)):
    try:
        entry = AppController(db).register_app(
            name=req.name,
            executable_path=req.executable_path,
            category=req.category,
            aliases=req.aliases,
            description=req.description,
        )
        apps = AppController(db).list_apps()
        return next(a for a in apps if a["id"] == entry.id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/apps/open", response_model=AppActionResponse, tags=["Applications"])
def open_app(req: AppActionRequest, db: Session = Depends(get_db)):
    if emergency_stop.is_active:
        raise HTTPException(status_code=423, detail="Emergency stop is active.")
    allowed, reason, _ = PermissionManager(db).check("app_launch")
    if not allowed:
        raise HTTPException(status_code=403, detail=reason)
    return AppController(db).open_app(req.app_id)


@router.post("/apps/focus", response_model=AppActionResponse, tags=["Applications"])
def focus_app(req: AppActionRequest, db: Session = Depends(get_db)):
    if emergency_stop.is_active:
        raise HTTPException(status_code=423, detail="Emergency stop is active.")
    return AppController(db).focus_app(req.app_id)


@router.post("/apps/close", response_model=AppActionResponse, tags=["Applications"])
def close_app(req: AppActionRequest, db: Session = Depends(get_db)):
    return AppController(db).close_app(req.app_id, confirm=req.confirm)


# --- Assistant Chat ---
@router.post("/assistant/chat", response_model=ChatResponse, tags=["Assistant"])
async def assistant_chat(req: ChatRequest, db: Session = Depends(get_db)):
    return await process_chat_command(
        db=db,
        user_text=req.message,
        conversation_id=req.conversation_id,
        provider_override=req.provider,
        dry_run=req.dry_run,
    )


@router.get("/assistant/conversations", tags=["Assistant"])
def list_conversations(db: Session = Depends(get_db)):
    convs = db.query(Conversation).order_by(Conversation.updated_at.desc()).limit(30).all()
    return [{"id": c.id, "title": c.title, "updated_at": c.updated_at} for c in convs]


@router.get("/assistant/conversations/{conversation_id}/messages", tags=["Assistant"])
def get_conversation_messages(conversation_id: str, db: Session = Depends(get_db)):
    msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "provider": m.provider,
            "intent": m.intent,
            "created_at": m.created_at,
        }
        for m in msgs
    ]


# --- Tasks ---
@router.get("/tasks", response_model=list[TaskResponse], tags=["Tasks"])
def list_tasks(limit: int = Query(default=30, ge=1, le=200), db: Session = Depends(get_db)):
    tasks = db.query(Task).order_by(Task.created_at.desc()).limit(limit).all()
    return [_task_to_response(t) for t in tasks]


@router.post("/tasks", response_model=TaskResponse, tags=["Tasks"])
def create_task(req: TaskCreateRequest, db: Session = Depends(get_db)):
    if emergency_stop.is_active:
        raise HTTPException(status_code=423, detail="Emergency stop is active. Clear it before creating tasks.")
    task = Task(
        id=f"task-{uuid.uuid4().hex[:10]}",
        title=req.title,
        intent=req.intent,
        status="pending" if not req.dry_run else "completed",
        progress=100 if req.dry_run else 0,
        plan_json=json.dumps([{"intent": req.intent, "target": req.target, "arguments": req.arguments, "dry_run": req.dry_run}]),
        result_json=json.dumps({"dry_run": req.dry_run, "message": "Queued safely."}),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _task_to_response(task)


@router.get("/tasks/{task_id}", response_model=TaskResponse, tags=["Tasks"])
def get_task(task_id: str, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    return _task_to_response(task)


@router.post("/tasks/{task_id}/cancel", response_model=TaskResponse, tags=["Tasks"])
def cancel_task(task_id: str, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    if task.status not in ("completed", "failed", "cancelled"):
        task.status = "cancelled"
        task.error_message = "Cancelled by user."
        db.commit()
        db.refresh(task)
        log_activity(db, "tasks", "task_cancelled", f"Cancelled task '{task.title}'.", "warning", "cancelled")
    return _task_to_response(task)


# --- Permissions ---
@router.get("/permissions", response_model=list[PermissionItem], tags=["Permissions"])
def get_permissions(db: Session = Depends(get_db)):
    return PermissionManager(db).list_permissions()


@router.post("/permissions/approve", response_model=PermissionItem, tags=["Permissions"])
def approve_permission(req: PermissionDecisionRequest, db: Session = Depends(get_db)):
    mgr = PermissionManager(db)
    try:
        return mgr.approve(req.permission_id, scope=req.scope, duration_minutes=req.duration_minutes)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.post("/permissions/revoke", response_model=PermissionItem, tags=["Permissions"])
def revoke_permission(req: PermissionDecisionRequest, db: Session = Depends(get_db)):
    mgr = PermissionManager(db)
    try:
        return mgr.revoke(req.permission_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# --- Files ---
@router.get("/files/folders", tags=["Files"])
def list_folders(db: Session = Depends(get_db)):
    folders = SafeFileManager(db).list_authorized_folders()
    return [
        {"id": f.id, "label": f.label, "path": f.path, "access_level": f.access_level, "approved": f.approved}
        for f in folders
    ]


@router.post("/files/folders/authorize", tags=["Files"])
def authorize_folder(req: FolderAuthorizeRequest, db: Session = Depends(get_db)):
    try:
        f = SafeFileManager(db).authorize_folder(req.label, req.path, req.access_level)
        return {"id": f.id, "label": f.label, "path": f.path, "access_level": f.access_level}
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/files/search", response_model=list[FileSearchResponseItem], tags=["Files"])
def search_files(
    query: str = Query(default=""),
    extension: Optional[str] = Query(default=None),
    folder_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    allowed, reason, _ = PermissionManager(db).check("file_read")
    if not allowed:
        raise HTTPException(status_code=403, detail=reason)
    return SafeFileManager(db).search(query=query, extension=extension, folder_id=folder_id, limit=limit)


@router.get("/files/preview", tags=["Files"])
def preview_file(path: str = Query(...), db: Session = Depends(get_db)):
    try:
        return SafeFileManager(db).preview(path)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/files/operate", tags=["Files"])
def operate_file(req: FileOperationRequest, db: Session = Depends(get_db)):
    allowed, reason, _ = PermissionManager(db).check("file_modify")
    if not allowed and req.confirm:
        raise HTTPException(status_code=403, detail=reason)
    try:
        return SafeFileManager(db).perform_operation(
            operation=req.operation,
            source=req.source,
            destination=req.destination,
            new_name=req.new_name,
            confirm=req.confirm,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# --- Workflows ---
@router.get("/workflows", response_model=list[WorkflowResponse], tags=["Workflows"])
def list_workflows(db: Session = Depends(get_db)):
    return [_workflow_to_response(wf) for wf in db.query(Workflow).order_by(Workflow.name.asc()).all()]


@router.post("/workflows", response_model=WorkflowResponse, tags=["Workflows"])
def create_workflow(req: WorkflowCreateRequest, db: Session = Depends(get_db)):
    wf_id = f"wf-{uuid.uuid4().hex[:8]}"
    wf = Workflow(
        id=wf_id,
        name=req.name.strip(),
        description=req.description.strip(),
        enabled=True,
        required_permissions_json=json.dumps(req.required_permissions),
        expected_result=req.expected_result.strip(),
    )
    db.add(wf)
    for i, s in enumerate(req.steps, start=1):
        db.add(
            WorkflowStep(
                id=f"{wf_id}-s{i}",
                workflow_id=wf_id,
                step_order=s.step_order or i,
                action=s.action,
                target=s.target,
                parameters_json=json.dumps(s.parameters),
                description=s.description,
            )
        )
    db.commit()
    db.refresh(wf)
    return _workflow_to_response(wf)


@router.post("/workflows/run", tags=["Workflows"])
def execute_workflow(req: WorkflowRunRequest, db: Session = Depends(get_db)):
    try:
        return run_workflow(db, req.workflow_id, dry_run=req.dry_run)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=423, detail=str(exc))


# --- Communications ---
@router.get("/messages", response_model=list[MessageDraftResponse], tags=["Communications"])
def list_message_drafts(db: Session = Depends(get_db)):
    return db.query(MessageDraft).order_by(MessageDraft.created_at.desc()).limit(50).all()


@router.post("/messages/draft", response_model=MessageDraftResponse, tags=["Communications"])
def draft_message(req: MessageDraftRequest, db: Session = Depends(get_db)):
    return create_message_draft(db, req.channel, req.recipient, req.subject, req.body)


@router.post("/messages/send", tags=["Communications"])
def send_message(req: MessageSendRequest, db: Session = Depends(get_db)):
    try:
        result = send_message_draft(db, req.draft_id, confirm=req.confirm)
        draft = result["draft"]
        return {
            "sent": result["sent"],
            "requires_confirmation": result["requires_confirmation"],
            "status": result["status"],
            "integration_mode": result.get("integration_mode", "mock"),
            "message": result["message"],
            "draft_id": draft.id,
        }
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# --- Calendar & Meetings ---
@router.get("/calendar/events", response_model=list[CalendarEvent], tags=["Meetings"])
def calendar_events():
    return get_mock_calendar_events()


# --- Memory ---
@router.get("/memory", response_model=list[MemoryResponse], tags=["Memory"])
def list_memories(db: Session = Depends(get_db)):
    return db.query(MemoryEntry).order_by(MemoryEntry.updated_at.desc()).all()


@router.post("/memory", response_model=MemoryResponse, tags=["Memory"])
def create_memory(req: MemoryCreateRequest, db: Session = Depends(get_db)):
    entry = MemoryEntry(
        id=f"mem-{uuid.uuid4().hex[:10]}",
        category=req.category.strip(),
        key=req.key.strip(),
        value=req.value.strip(),
        approved=True,
        source="user",
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    log_activity(db, "memory", "memory_saved", f"Saved approved memory '{entry.key}'.", "success")
    return entry


@router.delete("/memory/{memory_id}", tags=["Memory"])
def delete_memory(memory_id: str, db: Session = Depends(get_db)):
    entry = db.get(MemoryEntry, memory_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Memory entry not found.")
    db.delete(entry)
    db.commit()
    log_activity(db, "memory", "memory_deleted", f"Deleted memory '{entry.key}'.", "warning")
    return {"deleted": True, "id": memory_id}


# --- Activity & Integrations ---
@router.get("/activity", response_model=list[ActivityLogResponse], tags=["Activity"])
def list_activity(limit: int = Query(default=60, ge=1, le=300), db: Session = Depends(get_db)):
    return db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()


@router.get("/integrations", tags=["Settings"])
def list_integrations(db: Session = Depends(get_db)):
    rows = db.query(IntegrationSetting).order_by(IntegrationSetting.name.asc()).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "enabled": r.enabled,
            "status": r.status,
            "config": json.loads(r.config_json or "{}"),
        }
        for r in rows
    ]


# --- Providers & Preferences ---
@router.post("/providers/test", tags=["Settings"])
async def test_provider(req: ProviderTestRequest):
    provider = get_provider(req.provider, base_url=req.base_url, model=req.model)
    return await provider.test_connection()


@router.get("/preferences", tags=["Settings"])
def get_preferences(db: Session = Depends(get_db)):
    rows = db.query(UserPreference).all()
    return {r.key: json.loads(r.value_json or "null") for r in rows}


@router.put("/preferences/{key}", tags=["Settings"])
def update_preference(key: str, payload: dict, db: Session = Depends(get_db)):
    val = payload.get("value")
    pref = db.get(UserPreference, key)
    if pref:
        pref.value_json = json.dumps(val)
    else:
        db.add(UserPreference(key=key, value_json=json.dumps(val)))
    db.commit()
    return {"key": key, "value": val}


# --- Emergency Stop ---
@router.post("/emergency-stop", response_model=EmergencyStopResponse, tags=["Security"])
def trigger_emergency_stop(db: Session = Depends(get_db)):
    return emergency_stop.trigger(db)


@router.post("/emergency-stop/reset", tags=["Security"])
def reset_emergency_stop(db: Session = Depends(get_db)):
    return emergency_stop.reset(db)
