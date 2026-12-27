import { useEffect, useState } from "react";
import {
  AppWindow,
  Calendar,
  CheckCircle2,
  FileText,
  FolderOpen,
  Play,
  Plus,
  RefreshCw,
  Send,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  XCircle,
} from "lucide-react";
import { api } from "../services/api";
import type {
  ActivityLogItem,
  AppInfo,
  AuthorizedFolder,
  CalendarEvent,
  CapabilitiesInfo,
  FileItem,
  MemoryItem,
  MessageDraft,
  PermissionItem,
  WorkflowItem,
} from "../types";
import { StatusBadge } from "../components/StatusBadge";

export function ApplicationsPage() {
  const [apps, setApps] = useState<AppInfo[]>([]);
  const [feedback, setFeedback] = useState<string>("");
  const [name, setName] = useState("");
  const [exe, setExe] = useState("");

  const load = async () => {
    try {
      setApps(await api.apps());
    } catch (e) {
      setFeedback(`Error loading apps: ${(e as Error).message}`);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleOpen = async (id: string) => {
    try {
      const res = await api.openApp(id);
      setFeedback(`${res.message}${res.platform_note ? ` — ${res.platform_note}` : ""}`);
      await load();
    } catch (e) {
      setFeedback(`Blocked: ${(e as Error).message}`);
    }
  };

  const handleAdd = async (ev: React.FormEvent) => {
    ev.preventDefault();
    if (!name.trim() || !exe.trim()) return;
    try {
      await api.registerApp({ name, executable_path: exe });
      setName("");
      setExe("");
      setFeedback("Registered approved application.");
      await load();
    } catch (e) {
      setFeedback(`Error: ${(e as Error).message}`);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold">Approved Applications</h2>
          <p className="text-xs text-[#8B93A5]">Allowlisted launcher — arbitrary shell commands are disabled.</p>
        </div>
        <button onClick={() => void load()} className="glass-panel px-3 py-1.5 rounded-lg text-xs inline-flex items-center gap-1.5 hover:border-white/20">
          <RefreshCw className="w-3.5 h-3.5" /> Refresh
        </button>
      </div>

      {feedback && <div className="glass-panel-accent rounded-lg p-3 text-xs text-[#F4F5F8]">{feedback}</div>}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {apps.map((app) => (
          <div key={app.id} className="glass-panel rounded-xl p-4 flex flex-col gap-3">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-lg bg-[#FF263F]/10 text-[#FF263F]">
                  <AppWindow className="w-4 h-4" />
                </div>
                <div>
                  <div className="font-medium text-sm">{app.name}</div>
                  <div className="text-[11px] text-[#8B93A5] capitalize">{app.category}</div>
                </div>
              </div>
              <StatusBadge status={app.installed ? (app.running ? "online" : "WORKING") : "PARTIAL"} />
            </div>
            <p className="text-xs text-[#8B93A5]">{app.description}</p>
            <div className="text-[11px] font-mono text-[#8B93A5] truncate">
              {app.executable_path || "Not detected on current platform"}
            </div>
            <div className="flex gap-2 mt-auto pt-1">
              <button
                onClick={() => void handleOpen(app.id)}
                className="flex-1 py-1.5 rounded-lg bg-[#FF263F]/90 hover:bg-[#FF263F] text-white text-xs font-medium transition"
              >
                Launch
              </button>
              <button
                onClick={async () => {
                  const res = await api.focusApp(app.id);
                  setFeedback(res.message);
                }}
                className="px-3 py-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-xs transition"
              >
                Focus
              </button>
            </div>
          </div>
        ))}
      </div>

      <form onSubmit={handleAdd} className="glass-panel rounded-xl p-4 flex flex-wrap gap-3 items-end">
        <div className="flex-1 min-w-[160px]">
          <label className="block text-[11px] text-[#8B93A5] mb-1">Application Name</label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. VS Code"
            className="w-full bg-[#08090C] border border-white/10 rounded-lg px-3 py-1.5 text-sm outline-none focus:border-[#FF263F]"
          />
        </div>
        <div className="flex-[2] min-w-[220px]">
          <label className="block text-[11px] text-[#8B93A5] mb-1">Executable Path</label>
          <input
            value={exe}
            onChange={(e) => setExe(e.target.value)}
            placeholder="e.g. code.exe or full path"
            className="w-full bg-[#08090C] border border-white/10 rounded-lg px-3 py-1.5 text-sm font-mono outline-none focus:border-[#FF263F]"
          />
        </div>
        <button type="submit" className="px-4 py-1.5 rounded-lg bg-white/10 hover:bg-[#FF263F] text-xs font-medium inline-flex items-center gap-1.5 transition">
          <Plus className="w-3.5 h-3.5" /> Add to Allowlist
        </button>
      </form>
    </div>
  );
}

export function FilesPage() {
  const [folders, setFolders] = useState<AuthorizedFolder[]>([]);
  const [files, setFiles] = useState<FileItem[]>([]);
  const [query, setQuery] = useState("");
  const [preview, setPreview] = useState<{ name: string; content: string; note?: string } | null>(null);
  const [err, setErr] = useState("");

  const search = async () => {
    setErr("");
    try {
      const [flds, fls] = await Promise.all([api.folders(), api.searchFiles(query)]);
      setFolders(flds);
      setFiles(fls);
    } catch (e) {
      setErr((e as Error).message);
    }
  };

  useEffect(() => {
    void search();
  }, []);

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-semibold">Safe File Manager</h2>
        <p className="text-xs text-[#8B93A5]">Canonical path validation restricts access strictly to authorized directories.</p>
      </div>
      {err && <div className="glass-panel-accent p-3 rounded-lg text-xs text-[#FF5268]">{err}</div>}

      <div className="flex flex-wrap gap-2">
        {folders.map((f) => (
          <div key={f.id} className="glass-panel px-3 py-1.5 rounded-lg text-xs flex items-center gap-2">
            <FolderOpen className="w-3.5 h-3.5 text-[#FF263F]" />
            <span>{f.label}</span>
            <StatusBadge status={f.access_level} />
          </div>
        ))}
      </div>

      <div className="flex gap-2">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search filenames in authorized workspace..."
          className="flex-1 bg-[#11141B] border border-white/10 rounded-lg px-3 py-2 text-sm outline-none focus:border-[#FF263F]"
        />
        <button onClick={() => void search()} className="px-4 py-2 rounded-lg bg-[#FF263F] text-white text-xs font-medium">
          Search
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel rounded-xl p-4 space-y-2 max-h-96 overflow-y-auto scrollbar-thin">
          {files.length === 0 ? (
            <p className="text-xs text-[#8B93A5]">No matching files found in authorized folders.</p>
          ) : (
            files.map((item) => (
              <button
                key={item.path}
                type="button"
                onClick={async () => {
                  if (item.is_dir) return;
                  try {
                    const p = await api.previewFile(item.path);
                    setPreview({ name: p.name, content: p.content, note: p.note });
                  } catch (e) {
                    setErr((e as Error).message);
                  }
                }}
                className="w-full text-left flex items-center justify-between p-2.5 rounded-lg hover:bg-white/5 transition"
              >
                <div className="flex items-center gap-2 min-w-0">
                  {item.is_dir ? <FolderOpen className="w-4 h-4 text-[#E9B44C]" /> : <FileText className="w-4 h-4 text-[#8B93A5]" />}
                  <span className="text-sm truncate">{item.relative_path}</span>
                </div>
                <span className="text-[11px] font-mono text-[#8B93A5]">{item.is_dir ? "DIR" : `${item.size_bytes} B`}</span>
              </button>
            ))
          )}
        </div>
        <div className="glass-panel rounded-xl p-4 min-h-[240px]">
          <div className="text-xs uppercase tracking-wider text-[#8B93A5] mb-2">
            {preview ? `Preview: ${preview.name}` : "Select a text file to preview"}
          </div>
          {preview ? (
            <pre className="text-xs font-mono text-[#F4F5F8] whitespace-pre-wrap overflow-auto max-h-80 scrollbar-thin">
              {preview.content || preview.note || "(empty)"}
            </pre>
          ) : (
            <p className="text-xs text-[#8B93A5]">File previews never modify or execute files.</p>
          )}
        </div>
      </div>
    </div>
  );
}

export function WorkflowsPage() {
  const [workflows, setWorkflows] = useState<WorkflowItem[]>([]);
  const [result, setResult] = useState<string>("");

  const load = async () => setWorkflows(await api.workflows());
  useEffect(() => {
    void load();
  }, []);

  const run = async (id: string, dryRun: boolean) => {
    try {
      const res = await api.runWorkflow(id, dryRun);
      setResult(`${res.message}\n${(res.steps_executed || []).map((s) => `  ${s.step}. [${s.status}] ${s.detail}`).join("\n")}`);
      await load();
    } catch (e) {
      setResult(`Error: ${(e as Error).message}`);
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-semibold">Automation Workflows</h2>
        <p className="text-xs text-[#8B93A5]">Reusable step-by-step automations with dry-run previews and permission gates.</p>
      </div>
      {result && (
        <pre className="glass-panel-accent rounded-xl p-3 text-xs font-mono whitespace-pre-wrap text-[#F4F5F8]">{result}</pre>
      )}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {workflows.map((wf) => (
          <div key={wf.id} className="glass-panel rounded-xl p-4 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-semibold text-sm">{wf.name}</h3>
                <p className="text-xs text-[#8B93A5] mt-0.5">{wf.description}</p>
              </div>
              {wf.last_status && <StatusBadge status={wf.last_status} />}
            </div>
            <ol className="text-xs text-[#8B93A5] space-y-1 pl-4 list-decimal">
              {wf.steps.map((s) => (
                <li key={s.step_order}>
                  <span className="text-[#F4F5F8] font-mono">{s.action}</span> — {s.description}
                </li>
              ))}
            </ol>
            <div className="flex gap-2 pt-1">
              <button onClick={() => void run(wf.id, true)} className="px-3 py-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-xs">
                Dry Run
              </button>
              <button onClick={() => void run(wf.id, false)} className="px-3 py-1.5 rounded-lg bg-[#FF263F] hover:bg-[#A61029] text-white text-xs font-medium inline-flex items-center gap-1.5">
                <Play className="w-3.5 h-3.5" /> Run Workflow
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function CommunicationsPage() {
  const [drafts, setDrafts] = useState<MessageDraft[]>([]);
  const [recipient, setRecipient] = useState("");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [feedback, setFeedback] = useState("");

  const load = async () => setDrafts(await api.messages());
  useEffect(() => {
    void load();
  }, []);

  const createDraft = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!recipient.trim() || !body.trim()) return;
    await api.draftMessage({ channel: "email", recipient, subject, body });
    setRecipient("");
    setSubject("");
    setBody("");
    setFeedback("Draft saved. Explicit confirmation required before sending.");
    await load();
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold">Communications</h2>
          <p className="text-xs text-[#8B93A5]">All outbound messages require explicit human approval.</p>
        </div>
        <StatusBadge status="MOCK" />
      </div>
      {feedback && <div className="glass-panel-accent rounded-lg p-3 text-xs">{feedback}</div>}

      <form onSubmit={createDraft} className="glass-panel rounded-xl p-4 space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <input value={recipient} onChange={(e) => setRecipient(e.target.value)} placeholder="Recipient (e.g. colleague@example.com)" className="bg-[#08090C] border border-white/10 rounded-lg px-3 py-2 text-sm outline-none focus:border-[#FF263F]" />
          <input value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="Subject" className="bg-[#08090C] border border-white/10 rounded-lg px-3 py-2 text-sm outline-none focus:border-[#FF263F]" />
        </div>
        <textarea value={body} onChange={(e) => setBody(e.target.value)} rows={3} placeholder="Message draft body..." className="w-full bg-[#08090C] border border-white/10 rounded-lg px-3 py-2 text-sm outline-none focus:border-[#FF263F]" />
        <button type="submit" className="px-4 py-2 rounded-lg bg-[#FF263F] text-white text-xs font-medium">
          Save Draft for Review
        </button>
      </form>

      <div className="space-y-2">
        {drafts.map((d) => (
          <div key={d.id} className="glass-panel rounded-xl p-4 flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div className="text-sm font-medium">{d.subject || "(no subject)"} — <span className="text-[#8B93A5]">{d.recipient}</span></div>
              <StatusBadge status={d.status} />
            </div>
            <p className="text-xs text-[#8B93A5]">{d.body}</p>
            {d.status === "draft" && (
              <div className="flex gap-2 pt-1">
                <button
                  onClick={async () => {
                    const res = await api.sendMessage(d.id, true);
                    setFeedback(res.message);
                    await load();
                  }}
                  className="px-3 py-1 rounded-lg bg-[#30C98B]/20 border border-[#30C98B]/40 text-[#30C98B] text-xs inline-flex items-center gap-1"
                >
                  <Send className="w-3 h-3" /> Confirm & Send (Mock)
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export function MeetingsPage() {
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  useEffect(() => {
    void api.calendarEvents().then(setEvents);
  }, []);
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold">Meetings & Calendar Assistant</h2>
          <p className="text-xs text-[#8B93A5]">Prepares agendas and notes. Autonomous call joining requires official integrations.</p>
        </div>
        <StatusBadge status="MOCK" />
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {events.map((e) => (
          <div key={e.id} className="glass-panel rounded-xl p-4 space-y-2.5">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2">
                <Calendar className="w-4 h-4 text-[#FF263F]" />
                <span className="font-semibold text-sm">{e.title}</span>
              </div>
              <StatusBadge status={e.source} />
            </div>
            <div className="text-xs text-[#8B93A5]">{e.platform} • {new Date(e.start_time).toLocaleString()}</div>
            <ul className="text-xs text-[#F4F5F8] list-disc pl-4 space-y-1">
              {e.agenda.map((a, i) => <li key={i}>{a}</li>)}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}

export function PermissionsPage() {
  const [items, setItems] = useState<PermissionItem[]>([]);
  const [msg, setMsg] = useState("");
  const load = async () => setItems(await api.permissions());
  useEffect(() => {
    void load();
  }, []);

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-semibold">Permissions & Security Center</h2>
        <p className="text-xs text-[#8B93A5]">Level 0: Read-only • Level 1: Reversible local • Level 2: Explicit approval • Level 3: Restricted.</p>
      </div>
      {msg && <div className="glass-panel-accent rounded-lg p-3 text-xs">{msg}</div>}
      <div className="space-y-2">
        {items.map((p) => (
          <div key={p.id} className="glass-panel rounded-xl p-4 flex flex-wrap items-center justify-between gap-3">
            <div className="min-w-[220px] flex-1">
              <div className="flex items-center gap-2">
                {p.level >= 3 ? <ShieldAlert className="w-4 h-4 text-[#FF5268]" /> : <ShieldCheck className="w-4 h-4 text-[#30C98B]" />}
                <span className="font-mono text-sm font-medium">{p.category}</span>
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/5 text-[#8B93A5]">LVL {p.level}</span>
                <StatusBadge status={p.status} />
              </div>
              <p className="text-xs text-[#8B93A5] mt-1">{p.description}</p>
            </div>
            {p.level < 3 ? (
              <div className="flex gap-2">
                <button
                  onClick={async () => {
                    try {
                      await api.approvePermission(p.id, "session");
                      setMsg(`Approved '${p.category}' for this session.`);
                      await load();
                    } catch (e) {
                      setMsg((e as Error).message);
                    }
                  }}
                  className="px-3 py-1 rounded-lg bg-[#30C98B]/15 text-[#30C98B] border border-[#30C98B]/30 text-xs inline-flex items-center gap-1"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                </button>
                <button
                  onClick={async () => {
                    await api.revokePermission(p.id);
                    setMsg(`Revoked '${p.category}'.`);
                    await load();
                  }}
                  className="px-3 py-1 rounded-lg bg-[#FF5268]/15 text-[#FF5268] border border-[#FF5268]/30 text-xs inline-flex items-center gap-1"
                >
                  <XCircle className="w-3.5 h-3.5" /> Revoke
                </button>
              </div>
            ) : (
              <span className="text-[11px] font-semibold text-[#FF5268] uppercase">Locked</span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export function MemoryPage() {
  const [items, setItems] = useState<MemoryItem[]>([]);
  const [key, setKey] = useState("");
  const [value, setValue] = useState("");
  const load = async () => setItems(await api.memories());
  useEffect(() => {
    void load();
  }, []);

  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!key.trim() || !value.trim()) return;
    await api.createMemory({ category: "preference", key, value });
    setKey("");
    setValue("");
    await load();
  };

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-semibold">Approved Memory</h2>
        <p className="text-xs text-[#8B93A5]">Stored locally in SQLite. Never store passwords, API keys, or secrets here.</p>
      </div>
      <form onSubmit={add} className="glass-panel rounded-xl p-4 flex flex-wrap gap-2">
        <input value={key} onChange={(e) => setKey(e.target.value)} placeholder="Preference key" className="bg-[#08090C] border border-white/10 rounded-lg px-3 py-1.5 text-sm flex-1 min-w-[140px]" />
        <input value={value} onChange={(e) => setValue(e.target.value)} placeholder="Value" className="bg-[#08090C] border border-white/10 rounded-lg px-3 py-1.5 text-sm flex-[2] min-w-[200px]" />
        <button type="submit" className="px-4 py-1.5 rounded-lg bg-[#FF263F] text-white text-xs font-medium">Save</button>
      </form>
      <div className="space-y-2">
        {items.map((m) => (
          <div key={m.id} className="glass-panel rounded-xl p-3 flex items-center justify-between gap-3">
            <div>
              <div className="text-xs font-mono text-[#FF263F]">{m.key}</div>
              <div className="text-sm text-[#F4F5F8]">{m.value}</div>
            </div>
            <button onClick={async () => { await api.deleteMemory(m.id); await load(); }} className="p-1.5 rounded hover:bg-[#FF5268]/20 text-[#8B93A5] hover:text-[#FF5268]">
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

export function ActivityPage() {
  const [logs, setLogs] = useState<ActivityLogItem[]>([]);
  const load = async () => setLogs(await api.activity());
  useEffect(() => {
    void load();
  }, []);
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold">Activity Audit Log</h2>
          <p className="text-xs text-[#8B93A5]">Immutable local trail of actions, approvals, and security events.</p>
        </div>
        <button onClick={() => void load()} className="glass-panel px-3 py-1.5 rounded-lg text-xs inline-flex items-center gap-1.5">
          <RefreshCw className="w-3.5 h-3.5" /> Refresh
        </button>
      </div>
      <div className="glass-panel rounded-xl overflow-hidden">
        <div className="divide-y divide-white/5 max-h-[520px] overflow-y-auto scrollbar-thin">
          {logs.map((l) => (
            <div key={l.id} className="p-3 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex items-center gap-2 min-w-0">
                <StatusBadge status={l.status} />
                <span className="font-mono text-[#8B93A5]">{l.category}</span>
                <span className="font-semibold text-[#F4F5F8]">{l.action}</span>
                <span className="text-[#8B93A5] truncate">{l.details}</span>
              </div>
              <span className="font-mono text-[10px] text-[#8B93A5]">{new Date(l.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function SettingsPage({
  reducedMotion,
  onToggleReducedMotion,
  onProviderChanged,
}: {
  reducedMotion: boolean;
  onToggleReducedMotion: (v: boolean) => void;
  onProviderChanged: (p: string) => void;
}) {
  const [provider, setProvider] = useState("offline");
  const [testResult, setTestResult] = useState("");
  const [integrations, setIntegrations] = useState<{ id: string; name: string; enabled: boolean; status: string }[]>([]);

  useEffect(() => {
    void api.preferences().then((p) => {
      if (typeof p.active_provider === "string") setProvider(p.active_provider);
    });
    void api.integrations().then(setIntegrations);
  }, []);

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold">Settings & AI Providers</h2>
        <p className="text-xs text-[#8B93A5]">Local-first configuration. No large models are ever downloaded automatically.</p>
      </div>

      <div className="glass-panel rounded-xl p-4 space-y-3">
        <h3 className="text-sm font-semibold">Active AI Provider</h3>
        <div className="flex flex-wrap gap-2">
          {["offline", "ollama", "lmstudio", "gemini", "mock"].map((p) => (
            <button
              key={p}
              onClick={async () => {
                setProvider(p);
                await api.setPreference("active_provider", p);
                onProviderChanged(p);
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium capitalize border transition ${
                provider === p ? "bg-[#FF263F] border-[#FF263F] text-white" : "bg-white/5 border-white/10 text-[#8B93A5]"
              }`}
            >
              {p}
            </button>
          ))}
          <button
            onClick={async () => {
              const res = await api.testProvider(provider);
              setTestResult(`[${res.status}] ${res.message}`);
            }}
            className="ml-auto px-3 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-xs"
          >
            Test Connection
          </button>
        </div>
        {testResult && <div className="text-xs font-mono text-[#30C98B]">{testResult}</div>}
      </div>

      <div className="glass-panel rounded-xl p-4 flex items-center justify-between">
        <div>
          <div className="text-sm font-medium">Reduced Motion Mode</div>
          <div className="text-xs text-[#8B93A5]">Reduces core and waveform animations for low-power hardware.</div>
        </div>
        <button
          onClick={() => onToggleReducedMotion(!reducedMotion)}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium border ${
            reducedMotion ? "bg-[#FF263F]/20 border-[#FF263F] text-[#FF263F]" : "bg-white/5 border-white/10 text-[#8B93A5]"
          }`}
        >
          {reducedMotion ? "Enabled" : "Disabled"}
        </button>
      </div>

      <div className="glass-panel rounded-xl p-4 space-y-2">
        <h3 className="text-sm font-semibold mb-2">Integrations Status Matrix</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
          {integrations.map((i) => (
            <div key={i.id} className="flex items-center justify-between p-2.5 rounded-lg bg-[#08090C]/60 border border-white/5">
              <span className="text-xs font-medium">{i.name}</span>
              <StatusBadge status={i.status} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function AboutPage() {
  const [caps, setCaps] = useState<CapabilitiesInfo | null>(null);
  useEffect(() => {
    void api.capabilities().then(setCaps);
  }, []);

  return (
    <div className="space-y-4">
      <div className="glass-panel-accent rounded-xl p-5 space-y-2">
        <h2 className="text-xl font-bold tracking-wide">ULTRON AI <span className="text-[#FF263F]">v1.0.0</span></h2>
        <p className="text-xs text-[#8B93A5]">
          Local-first, security-hardened Windows desktop personal AI assistant engineered for Windows 10/11 (16 GB RAM, RTX 2050 4 GB VRAM).
        </p>
      </div>
      {caps && (
        <div className="glass-panel rounded-xl p-4 space-y-3">
          <h3 className="text-sm font-semibold">Accurate Feature Readiness Matrix</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
            {Object.entries(caps.feature_matrix).map(([k, v]) => (
              <div key={k} className="flex items-center justify-between p-2.5 rounded-lg bg-[#08090C]/60 border border-white/5">
                <span className="text-xs font-mono text-[#F4F5F8]">{k}</span>
                <StatusBadge status={v} />
              </div>
            ))}
          </div>
          <p className="text-[11px] text-[#8B93A5]">{caps.desktop_automation.note}</p>
        </div>
      )}
    </div>
  );
}
