"""Pydantic request and response schemas for ULTRON AI API."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


FeatureStatus = Literal["WORKING", "PARTIAL", "MOCK", "PLANNED", "BLOCKED"]


class HealthResponse(BaseModel):
    status: str = "ok"
    app: str = "ULTRON AI"
    version: str = "1.0.0"
    platform: str
    environment: str
    database: str
    emergency_stop_active: bool
    active_provider: str
    timestamp: datetime


class SystemStatusResponse(BaseModel):
    cpu_percent: float
    cpu_count: int
    ram_percent: float
    ram_used_gb: float
    ram_total_gb: float
    ram_available_gb: float
    disk_percent: float
    disk_used_gb: float
    disk_total_gb: float
    network_sent_mb: float
    network_recv_mb: float
    running_processes: int
    gpu_info: Optional[str] = None
    backend_status: str = "online"
    ai_provider: str
    ai_provider_status: str
    emergency_stop_active: bool
    uptime_seconds: float
    timestamp: datetime


class AppInfo(BaseModel):
    id: str
    name: str
    category: str
    approved: bool
    installed: bool
    running: bool
    is_user_added: bool
    description: str
    executable_path: Optional[str] = None
    aliases: list[str] = Field(default_factory=list)


class AppActionRequest(BaseModel):
    app_id: str = Field(..., min_length=1, max_length=64)
    confirm: bool = False


class AppRegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    executable_path: str = Field(..., min_length=1, max_length=400)
    category: str = Field(default="user")
    aliases: list[str] = Field(default_factory=list)
    description: str = Field(default="")


class AppActionResponse(BaseModel):
    success: bool
    app_id: str
    action: str
    status: str
    message: str
    pid: Optional[int] = None
    platform_note: Optional[str] = None


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[str] = None
    provider: Optional[str] = None
    dry_run: bool = False


class StructuredPlan(BaseModel):
    intent: str = Field(..., max_length=80)
    target: str = Field(default="", max_length=200)
    arguments: dict[str, Any] = Field(default_factory=dict)
    explanation: str = Field(default="", max_length=500)
    requires_approval: bool = False
    permission_category: Optional[str] = None


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    reply: str
    provider: str
    intent: str
    plan: Optional[StructuredPlan] = None
    task_id: Optional[str] = None
    requires_approval: bool = False
    status: str = "ok"
    created_at: datetime


class TaskCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    intent: str = Field(..., min_length=1, max_length=80)
    target: str = Field(default="")
    arguments: dict[str, Any] = Field(default_factory=dict)
    dry_run: bool = False


class TaskResponse(BaseModel):
    id: str
    title: str
    intent: str
    status: str
    progress: int
    plan: list[dict[str, Any]] = Field(default_factory=list)
    result: dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class PermissionItem(BaseModel):
    id: str
    category: str
    target: str
    level: int
    status: str
    scope: str
    description: str
    expires_at: Optional[datetime] = None
    updated_at: datetime


class PermissionDecisionRequest(BaseModel):
    permission_id: str = Field(..., min_length=1, max_length=64)
    scope: Literal["persistent", "session", "once"] = "session"
    duration_minutes: Optional[int] = Field(default=None, ge=1, le=10080)


class FileSearchResponseItem(BaseModel):
    name: str
    path: str
    relative_path: str
    is_dir: bool
    size_bytes: int
    extension: str
    modified_at: datetime


class FileOperationRequest(BaseModel):
    operation: Literal["mkdir", "copy", "move", "rename"]
    source: str
    destination: Optional[str] = None
    new_name: Optional[str] = None
    confirm: bool = False


class FolderAuthorizeRequest(BaseModel):
    label: str = Field(..., min_length=1, max_length=120)
    path: str = Field(..., min_length=1, max_length=500)
    access_level: Literal["read", "read_write"] = "read"


class WorkflowStepSchema(BaseModel):
    step_order: int = 1
    action: str
    target: str = ""
    parameters: dict[str, Any] = Field(default_factory=dict)
    description: str = ""


class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: str
    enabled: bool
    required_permissions: list[str]
    expected_result: str
    last_run_at: Optional[datetime] = None
    last_status: Optional[str] = None
    steps: list[WorkflowStepSchema] = Field(default_factory=list)


class WorkflowCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    description: str = ""
    required_permissions: list[str] = Field(default_factory=list)
    expected_result: str = ""
    steps: list[WorkflowStepSchema] = Field(default_factory=list)


class WorkflowRunRequest(BaseModel):
    workflow_id: str
    dry_run: bool = False


class MessageDraftRequest(BaseModel):
    channel: Literal["email", "teams", "slack", "mock"] = "email"
    recipient: str = Field(..., min_length=1, max_length=200)
    subject: str = Field(default="", max_length=300)
    body: str = Field(..., min_length=1, max_length=10000)


class MessageDraftResponse(BaseModel):
    id: str
    channel: str
    recipient: str
    subject: str
    body: str
    status: str
    integration_mode: str
    created_at: datetime
    sent_at: Optional[datetime] = None


class MessageSendRequest(BaseModel):
    draft_id: str
    confirm: bool = False


class MemoryCreateRequest(BaseModel):
    category: str = Field(default="preference", max_length=60)
    key: str = Field(..., min_length=1, max_length=120)
    value: str = Field(..., min_length=1, max_length=2000)


class MemoryResponse(BaseModel):
    id: str
    category: str
    key: str
    value: str
    approved: bool
    source: str
    created_at: datetime
    updated_at: datetime


class ActivityLogResponse(BaseModel):
    id: str
    level: str
    category: str
    action: str
    details: str
    status: str
    created_at: datetime


class CalendarEvent(BaseModel):
    id: str
    title: str
    start_time: str
    end_time: str
    organizer: str
    platform: str
    meeting_link: str
    agenda: list[str] = Field(default_factory=list)
    source: str = "MOCK"


class ProviderTestRequest(BaseModel):
    provider: Literal["offline", "ollama", "lmstudio", "gemini", "mock"]
    base_url: Optional[str] = None
    model: Optional[str] = None


class EmergencyStopResponse(BaseModel):
    active: bool
    cancelled_tasks: int
    stopped_subsystems: list[str]
    message: str
    timestamp: datetime


class ErrorResponse(BaseModel):
    error: str
    detail: str
    code: str
