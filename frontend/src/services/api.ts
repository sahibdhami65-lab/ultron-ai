import type {
  ActivityLogItem,
  AppInfo,
  AuthorizedFolder,
  CalendarEvent,
  CapabilitiesInfo,
  ChatResponse,
  FileItem,
  HealthInfo,
  MemoryItem,
  MessageDraft,
  PermissionItem,
  SystemStatus,
  TaskItem,
  WorkflowItem,
} from "../types";

const API_BASE =
  (import.meta.env.VITE_API_BASE as string | undefined) || "http://127.0.0.1:8765/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || err.message || detail;
    } catch {
      // ignore non-JSON body
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthInfo>("/health"),
  systemStatus: () => request<SystemStatus>("/system/status"),
  capabilities: () => request<CapabilitiesInfo>("/system/capabilities"),

  apps: () => request<AppInfo[]>("/apps"),
  openApp: (app_id: string) =>
    request<{ success: boolean; status: string; message: string; platform_note?: string }>("/apps/open", {
      method: "POST",
      body: JSON.stringify({ app_id }),
    }),
  focusApp: (app_id: string) =>
    request<{ success: boolean; status: string; message: string }>("/apps/focus", {
      method: "POST",
      body: JSON.stringify({ app_id }),
    }),
  closeApp: (app_id: string, confirm = false) =>
    request<{ success: boolean; status: string; message: string }>("/apps/close", {
      method: "POST",
      body: JSON.stringify({ app_id, confirm }),
    }),
  registerApp: (payload: { name: string; executable_path: string; category?: string; description?: string }) =>
    request<AppInfo>("/apps/register", { method: "POST", body: JSON.stringify(payload) }),

  chat: (message: string, conversation_id?: string, dry_run = false) =>
    request<ChatResponse>("/assistant/chat", {
      method: "POST",
      body: JSON.stringify({ message, conversation_id, dry_run }),
    }),

  tasks: () => request<TaskItem[]>("/tasks"),
  cancelTask: (task_id: string) =>
    request<TaskItem>(`/tasks/${task_id}/cancel`, { method: "POST" }),

  permissions: () => request<PermissionItem[]>("/permissions"),
  approvePermission: (permission_id: string, scope: "persistent" | "session" | "once" = "session") =>
    request<PermissionItem>("/permissions/approve", {
      method: "POST",
      body: JSON.stringify({ permission_id, scope }),
    }),
  revokePermission: (permission_id: string) =>
    request<PermissionItem>("/permissions/revoke", {
      method: "POST",
      body: JSON.stringify({ permission_id }),
    }),

  folders: () => request<AuthorizedFolder[]>("/files/folders"),
  searchFiles: (query = "", extension = "") => {
    const params = new URLSearchParams();
    if (query) params.set("query", query);
    if (extension) params.set("extension", extension);
    return request<FileItem[]>(`/files/search?${params.toString()}`);
  },
  previewFile: (path: string) =>
    request<{ name: string; previewable: boolean; content: string; note?: string }>(
      `/files/preview?path=${encodeURIComponent(path)}`
    ),

  workflows: () => request<WorkflowItem[]>("/workflows"),
  runWorkflow: (workflow_id: string, dry_run = false) =>
    request<{ success: boolean; status: string; message: string; steps_executed: { step: number; action: string; status: string; detail: string }[] }>(
      "/workflows/run",
      { method: "POST", body: JSON.stringify({ workflow_id, dry_run }) }
    ),

  messages: () => request<MessageDraft[]>("/messages"),
  draftMessage: (payload: { channel: string; recipient: string; subject: string; body: string }) =>
    request<MessageDraft>("/messages/draft", { method: "POST", body: JSON.stringify(payload) }),
  sendMessage: (draft_id: string, confirm: boolean) =>
    request<{ sent: boolean; requires_confirmation: boolean; status: string; message: string }>(
      "/messages/send",
      { method: "POST", body: JSON.stringify({ draft_id, confirm }) }
    ),

  calendarEvents: () => request<CalendarEvent[]>("/calendar/events"),

  memories: () => request<MemoryItem[]>("/memory"),
  createMemory: (payload: { category: string; key: string; value: string }) =>
    request<MemoryItem>("/memory", { method: "POST", body: JSON.stringify(payload) }),
  deleteMemory: (id: string) =>
    request<{ deleted: boolean }>(`/memory/${id}`, { method: "DELETE" }),

  activity: () => request<ActivityLogItem[]>("/activity"),

  integrations: () =>
    request<{ id: string; name: string; enabled: boolean; status: string; config: Record<string, unknown> }[]>(
      "/integrations"
    ),

  preferences: () => request<Record<string, unknown>>("/preferences"),
  setPreference: (key: string, value: unknown) =>
    request<{ key: string; value: unknown }>(`/preferences/${key}`, {
      method: "PUT",
      body: JSON.stringify({ value }),
    }),
  testProvider: (provider: string, base_url?: string, model?: string) =>
    request<{ provider: string; connected: boolean; status: string; message: string; models?: string[] }>(
      "/providers/test",
      { method: "POST", body: JSON.stringify({ provider, base_url, model }) }
    ),

  emergencyStop: () =>
    request<{ active: boolean; cancelled_tasks: number; message: string }>("/emergency-stop", {
      method: "POST",
    }),
  resetEmergencyStop: () =>
    request<{ active: boolean; message: string }>("/emergency-stop/reset", {
      method: "POST",
    }),
};
