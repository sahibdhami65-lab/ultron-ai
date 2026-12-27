import { useEffect, useRef, useState } from "react";
import {
  Activity,
  AppWindow,
  Brain,
  Calendar,
  Cpu,
  FolderOpen,
  HardDrive,
  Info,
  LayoutDashboard,
  Mail,
  MemoryStick,
  MessageSquare,
  Mic,
  MicOff,
  Network,
  Send,
  Settings,
  Shield,
  Workflow,
} from "lucide-react";
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { EmergencyStop } from "./components/EmergencyStop";
import { ResourceCard } from "./components/ResourceCard";
import { StatusBadge } from "./components/StatusBadge";
import { UltronCore } from "./components/UltronCore";
import { VoiceWaveform } from "./components/VoiceWaveform";
import {
  AboutPage,
  ActivityPage,
  ApplicationsPage,
  CommunicationsPage,
  FilesPage,
  MeetingsPage,
  MemoryPage,
  PermissionsPage,
  SettingsPage,
  WorkflowsPage,
} from "./pages/FeaturePages";
import { api } from "./services/api";
import type { ChatMessage, PageId, PermissionItem, SystemStatus, TaskItem } from "./types";

const NAV_ITEMS: { id: PageId; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "assistant", label: "Assistant", icon: MessageSquare },
  { id: "applications", label: "Applications", icon: AppWindow },
  { id: "files", label: "Files", icon: FolderOpen },
  { id: "workflows", label: "Workflows", icon: Workflow },
  { id: "communications", label: "Communications", icon: Mail },
  { id: "meetings", label: "Meetings", icon: Calendar },
  { id: "activity", label: "Activity", icon: Activity },
  { id: "memory", label: "Memory", icon: Brain },
  { id: "permissions", label: "Permissions", icon: Shield },
  { id: "settings", label: "Settings", icon: Settings },
  { id: "about", label: "About", icon: Info },
];

export default function App() {
  const [page, setPage] = useState<PageId>("dashboard");
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [history, setHistory] = useState<{ t: string; cpu: number; ram: number }[]>([]);
  const [backendOnline, setBackendOnline] = useState(false);
  const [stopActive, setStopActive] = useState(false);
  const [stopBusy, setStopBusy] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [listening, setListening] = useState(false);

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "ULTRON AI online. Local deterministic engine is ready offline. Try 'Open Notepad', 'System status', 'Search files', or 'Run Study Mode'.",
      provider: "offline",
      intent: "greeting",
      timestamp: new Date().toISOString(),
    },
  ]);
  const [conversationId, setConversationId] = useState<string | undefined>(undefined);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  const [pendingPerms, setPendingPerms] = useState<PermissionItem[]>([]);
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const endRef = useRef<HTMLDivElement>(null);

  const fetchSnapshot = async () => {
    try {
      const [sys, perms, tks] = await Promise.all([api.systemStatus(), api.permissions(), api.tasks()]);
      setStatus(sys);
      setBackendOnline(true);
      setStopActive(sys.emergency_stop_active);
      setPendingPerms(perms.filter((p) => p.status === "pending" && p.level < 3));
      setTasks(tks.slice(0, 6));
      setHistory((prev) => [
        ...prev.slice(-19),
        { t: new Date().toLocaleTimeString([], { hour12: false, minute: "2-digit", second: "2-digit" }), cpu: sys.cpu_percent, ram: sys.ram_percent },
      ]);
    } catch {
      setBackendOnline(false);
    }
  };

  useEffect(() => {
    void fetchSnapshot();
    const id = window.setInterval(() => void fetchSnapshot(), 4000);
    return () => window.clearInterval(id);
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth" });
  }, [messages, reducedMotion]);

  const sendCommand = async (textOverride?: string) => {
    const text = (textOverride ?? input).trim();
    if (!text || sending) return;
    setInput("");
    setMessages((prev) => [
      ...prev,
      { id: `u-${Date.now()}`, role: "user", content: text, timestamp: new Date().toISOString() },
    ]);
    setSending(true);
    try {
      const res = await api.chat(text, conversationId);
      setConversationId(res.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          id: res.message_id,
          role: "assistant",
          content: res.reply,
          provider: res.provider,
          intent: res.intent,
          timestamp: res.created_at,
        },
      ]);
      void fetchSnapshot();
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          role: "system",
          content: `Backend error: ${(e as Error).message}`,
          timestamp: new Date().toISOString(),
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleEmergencyStop = async () => {
    setStopBusy(true);
    try {
      const res = await api.emergencyStop();
      setStopActive(res.active);
      setListening(false);
      setMessages((prev) => [
        ...prev,
        { id: `stop-${Date.now()}`, role: "system", content: res.message, timestamp: new Date().toISOString() },
      ]);
      void fetchSnapshot();
    } finally {
      setStopBusy(false);
    }
  };

  const handleResetStop = async () => {
    setStopBusy(true);
    try {
      const res = await api.resetEmergencyStop();
      setStopActive(res.active);
      setMessages((prev) => [
        ...prev,
        { id: `resume-${Date.now()}`, role: "system", content: res.message, timestamp: new Date().toISOString() },
      ]);
    } finally {
      setStopBusy(false);
    }
  };

  const chatView = (
    <div className="glass-panel rounded-xl flex flex-col h-[420px]">
      <div className="px-4 py-2.5 border-b border-white/5 flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#F4F5F8]">
          <MessageSquare className="w-4 h-4 text-[#FF263F]" />
          Assistant Command Channel
        </div>
        <div className="flex items-center gap-3">
          <VoiceWaveform active={listening} reducedMotion={reducedMotion} />
          <span className="text-[11px] font-mono text-[#8B93A5]">{status?.ai_provider || "offline"}</span>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3 scrollbar-thin">
        {messages.map((m) => (
          <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[82%] rounded-xl px-3.5 py-2.5 text-sm leading-relaxed ${
                m.role === "user"
                  ? "bg-[#FF263F]/20 border border-[#FF263F]/35 text-[#F4F5F8]"
                  : m.role === "system"
                    ? "bg-[#E9B44C]/10 border border-[#E9B44C]/30 text-[#E9B44C] text-xs font-mono"
                    : "bg-white/5 border border-white/10 text-[#F4F5F8]"
              }`}
            >
              <div>{m.content}</div>
              {m.intent && (
                <div className="mt-1 text-[10px] font-mono text-[#8B93A5]">
                  intent: {m.intent} • {m.provider || "offline"}
                </div>
              )}
            </div>
          </div>
        ))}
        <div ref={endRef} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendCommand();
        }}
        className="p-3 border-t border-white/5 flex items-center gap-2"
      >
        <button
          type="button"
          onClick={() => setListening((v) => !v)}
          className={`p-2 rounded-lg border transition ${
            listening
              ? "bg-[#FF263F] border-[#FF263F] text-white"
              : "bg-white/5 border-white/10 text-[#8B93A5] hover:text-white"
          }`}
          title="Push-to-talk (visible, user-controlled)"
        >
          {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
        </button>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type a command (e.g. 'Open Notepad', 'System status', 'Search files')..."
          className="flex-1 bg-[#08090C] border border-white/10 rounded-lg px-3 py-2 text-sm outline-none focus:border-[#FF263F]"
        />
        <button
          type="submit"
          disabled={sending}
          className="px-4 py-2 rounded-lg bg-[#FF263F] hover:bg-[#A61029] disabled:opacity-50 text-white text-xs font-semibold inline-flex items-center gap-1.5 transition"
        >
          <Send className="w-3.5 h-3.5" /> Send
        </button>
      </form>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#08090C] text-[#F4F5F8]">
      {/* Sidebar */}
      <aside className="w-56 shrink-0 border-r border-white/5 bg-[#0B0D12]/90 hidden md:flex flex-col p-3 gap-1">
        <div className="px-3 py-3 mb-2 flex items-center gap-2.5">
          <div className="w-3 h-3 rounded-full bg-[#FF263F] shadow-[0_0_12px_#FF263F]" />
          <div>
            <div className="text-sm font-bold tracking-widest">ULTRON AI</div>
            <div className="text-[10px] text-[#8B93A5] uppercase tracking-wider">Control Core v1.0</div>
          </div>
        </div>
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setPage(id)}
            className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition ${
              page === id
                ? "bg-[#FF263F]/15 text-[#FF263F] border border-[#FF263F]/30"
                : "text-[#8B93A5] hover:bg-white/5 hover:text-[#F4F5F8] border border-transparent"
            }`}
          >
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 border-b border-white/5 bg-[#0B0D12]/70 backdrop-blur px-5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <span className="text-xs font-mono uppercase tracking-wider text-[#8B93A5]">Backend</span>
            <StatusBadge status={backendOnline ? "online" : "error"} />
            <span className="hidden sm:inline text-xs text-[#8B93A5]">
              AI: <span className="font-mono text-[#F4F5F8]">{status?.ai_provider || "offline"}</span>
            </span>
          </div>
          <EmergencyStop active={stopActive} busy={stopBusy} onTrigger={handleEmergencyStop} onReset={handleResetStop} />
        </header>

        <main className="flex-1 p-5 overflow-y-auto scrollbar-thin space-y-5">
          {page === "dashboard" && (
            <>
              <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
                <div className="glass-panel-accent rounded-2xl p-6 flex flex-col items-center justify-center gap-3">
                  <UltronCore
                    active={backendOnline}
                    stopped={stopActive}
                    listening={listening}
                    reducedMotion={reducedMotion}
                    size="lg"
                  />
                  <div className="text-center">
                    <div className="text-sm font-bold tracking-widest">
                      {stopActive ? "EMERGENCY STOP ENGAGED" : backendOnline ? "CORE OPERATIONAL" : "BACKEND OFFLINE"}
                    </div>
                    <div className="text-xs text-[#8B93A5] mt-0.5">
                      {status?.gpu_info || "Standard CPU/RAM monitoring active"}
                    </div>
                  </div>
                  <div className="flex flex-wrap justify-center gap-1.5 pt-1">
                    {["System status", "Search files", "Run Study Mode"].map((q) => (
                      <button
                        key={q}
                        onClick={() => void sendCommand(q)}
                        className="px-2.5 py-1 rounded-md bg-white/5 hover:bg-[#FF263F]/20 text-[11px] border border-white/10 transition"
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="xl:col-span-2">{chatView}</div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
                <ResourceCard
                  title="CPU Usage"
                  value={status ? `${status.cpu_percent}%` : "--"}
                  subtitle={status ? `${status.cpu_count} logical cores` : "Waiting for backend"}
                  percent={status?.cpu_percent}
                  icon={Cpu}
                />
                <ResourceCard
                  title="Memory (RAM)"
                  value={status ? `${status.ram_percent}%` : "--"}
                  subtitle={status ? `${status.ram_used_gb} / ${status.ram_total_gb} GB (${status.ram_available_gb} free)` : "--"}
                  percent={status?.ram_percent}
                  icon={MemoryStick}
                  tone="warning"
                />
                <ResourceCard
                  title="Disk Storage"
                  value={status ? `${status.disk_percent}%` : "--"}
                  subtitle={status ? `${status.disk_used_gb} / ${status.disk_total_gb} GB used` : "--"}
                  percent={status?.disk_percent}
                  icon={HardDrive}
                  tone="success"
                />
                <ResourceCard
                  title="Network & Procs"
                  value={status ? `${status.running_processes}` : "--"}
                  subtitle={status ? `RX ${status.network_recv_mb} MB • TX ${status.network_sent_mb} MB` : "--"}
                  icon={Network}
                />
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                <div className="lg:col-span-2 glass-panel rounded-xl p-4">
                  <div className="text-xs uppercase tracking-wider text-[#8B93A5] mb-3">Live Telemetry (CPU / RAM %)</div>
                  <div className="h-48">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={history}>
                        <XAxis dataKey="t" stroke="#8B93A5" fontSize={10} />
                        <YAxis domain={[0, 100]} stroke="#8B93A5" fontSize={10} />
                        <Tooltip contentStyle={{ background: "#11141B", border: "1px solid rgba(255,255,255,0.1)", fontSize: 12 }} />
                        <Area type="monotone" dataKey="cpu" stroke="#FF263F" fill="#FF263F" fillOpacity={0.18} />
                        <Area type="monotone" dataKey="ram" stroke="#E9B44C" fill="#E9B44C" fillOpacity={0.12} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="glass-panel rounded-xl p-4 space-y-3">
                  <div className="text-xs uppercase tracking-wider text-[#8B93A5]">Pending Approvals ({pendingPerms.length})</div>
                  <div className="space-y-2 max-h-44 overflow-y-auto scrollbar-thin">
                    {pendingPerms.length === 0 ? (
                      <p className="text-xs text-[#8B93A5]">No pending permission requests.</p>
                    ) : (
                      pendingPerms.slice(0, 4).map((p) => (
                        <div key={p.id} className="p-2 rounded-lg bg-white/5 flex items-center justify-between gap-2 text-xs">
                          <span className="font-mono truncate">{p.category}</span>
                          <button
                            onClick={() => setPage("permissions")}
                            className="text-[#FF263F] hover:underline text-[11px] shrink-0"
                          >
                            Review
                          </button>
                        </div>
                      ))
                    )}
                  </div>
                  <div className="border-t border-white/5 pt-2">
                    <div className="text-[11px] text-[#8B93A5] mb-1">Recent Tasks</div>
                    {tasks.length === 0 ? (
                      <p className="text-[11px] text-[#8B93A5]">No tasks yet.</p>
                    ) : (
                      tasks.slice(0, 3).map((t) => (
                        <div key={t.id} className="flex items-center justify-between text-[11px] py-0.5">
                          <span className="truncate">{t.title}</span>
                          <StatusBadge status={t.status} />
                        </div>
                      ))
                    )}
                  </div>
                </div>
              </div>
            </>
          )}

          {page === "assistant" && (
            <div className="space-y-4">
              <h2 className="text-xl font-semibold">ULTRON Assistant</h2>
              {chatView}
            </div>
          )}
          {page === "applications" && <ApplicationsPage />}
          {page === "files" && <FilesPage />}
          {page === "workflows" && <WorkflowsPage />}
          {page === "communications" && <CommunicationsPage />}
          {page === "meetings" && <MeetingsPage />}
          {page === "activity" && <ActivityPage />}
          {page === "memory" && <MemoryPage />}
          {page === "permissions" && <PermissionsPage />}
          {page === "settings" && (
            <SettingsPage
              reducedMotion={reducedMotion}
              onToggleReducedMotion={setReducedMotion}
              onProviderChanged={() => void fetchSnapshot()}
            />
          )}
          {page === "about" && <AboutPage />}
        </main>
      </div>
    </div>
  );
}
