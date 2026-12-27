export type PageId =
  | "dashboard"
  | "assistant"
  | "applications"
  | "files"
  | "workflows"
  | "communications"
  | "meetings"
  | "activity"
  | "memory"
  | "permissions"
  | "settings"
  | "about";

export interface HealthInfo {
  status: string;
  app: string;
  version: string;
  platform: string;
  environment: string;
  database: string;
  emergency_stop_active: boolean;
  active_provider: string;
  timestamp: string;
}

export interface SystemStatus {
  cpu_percent: number;
  cpu_count: number;
  ram_percent: number;
  ram_used_gb: number;
  ram_total_gb: number;
  ram_available_gb: number;
  disk_percent: number;
  disk_used_gb: number;
  disk_total_gb: number;
  network_sent_mb: number;
  network_recv_mb: number;
  running_processes: number;
  gpu_info: string | null;
  backend_status: string;
  ai_provider: string;
  ai_provider_status: string;
  emergency_stop_active: boolean;
  uptime_seconds: number;
  timestamp: string;
}

export interface AppInfo {
  id: string;
  name: string;
  category: string;
  approved: boolean;
  installed: boolean;
  running: boolean;
  is_user_added: boolean;
  description: string;
  executable_path: string | null;
  aliases: string[];
}

export interface ChatResponse {
  conversation_id: string;
  message_id: string;
  reply: string;
  provider: string;
  intent: string;
  task_id: string | null;
  requires_approval: boolean;
  status: string;
  created_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  provider?: string;
  intent?: string;
  timestamp: string;
}

export interface PermissionItem {
  id: string;
  category: string;
  target: string;
  level: number;
  status: string;
  scope: string;
  description: string;
  expires_at: string | null;
  updated_at: string;
}

export interface FileItem {
  name: string;
  path: string;
  relative_path: string;
  is_dir: boolean;
  size_bytes: number;
  extension: string;
  modified_at: string;
}

export interface AuthorizedFolder {
  id: string;
  label: string;
  path: string;
  access_level: string;
  approved: boolean;
}

export interface WorkflowItem {
  id: string;
  name: string;
  description: string;
  enabled: boolean;
  required_permissions: string[];
  expected_result: string;
  last_run_at: string | null;
  last_status: string | null;
  steps: {
    step_order: number;
    action: string;
    target: string;
    parameters: Record<string, unknown>;
    description: string;
  }[];
}

export interface MessageDraft {
  id: string;
  channel: string;
  recipient: string;
  subject: string;
  body: string;
  status: string;
  integration_mode: string;
  created_at: string;
  sent_at: string | null;
}

export interface CalendarEvent {
  id: string;
  title: string;
  start_time: string;
  end_time: string;
  organizer: string;
  platform: string;
  meeting_link: string;
  agenda: string[];
  source: string;
}

export interface MemoryItem {
  id: string;
  category: string;
  key: string;
  value: string;
  approved: boolean;
  source: string;
  created_at: string;
  updated_at: string;
}

export interface ActivityLogItem {
  id: string;
  level: string;
  category: string;
  action: string;
  details: string;
  status: string;
  created_at: string;
}

export interface TaskItem {
  id: string;
  title: string;
  intent: string;
  status: string;
  progress: number;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface CapabilitiesInfo {
  speech: {
    status: string;
    push_to_talk: boolean;
    continuous_recording: boolean;
    engines: Record<string, boolean>;
    note: string;
  };
  desktop_automation: {
    status: string;
    platform: string;
    pywinauto_installed: boolean;
    note: string;
  };
  feature_matrix: Record<string, string>;
}
