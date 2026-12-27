interface StatusBadgeProps {
  status: string;
}

const STYLES: Record<string, string> = {
  WORKING: "bg-[#30C98B]/15 text-[#30C98B] border-[#30C98B]/30",
  approved: "bg-[#30C98B]/15 text-[#30C98B] border-[#30C98B]/30",
  completed: "bg-[#30C98B]/15 text-[#30C98B] border-[#30C98B]/30",
  launched: "bg-[#30C98B]/15 text-[#30C98B] border-[#30C98B]/30",
  ok: "bg-[#30C98B]/15 text-[#30C98B] border-[#30C98B]/30",
  online: "bg-[#30C98B]/15 text-[#30C98B] border-[#30C98B]/30",
  sent: "bg-[#30C98B]/15 text-[#30C98B] border-[#30C98B]/30",
  PARTIAL: "bg-[#E9B44C]/15 text-[#E9B44C] border-[#E9B44C]/30",
  pending: "bg-[#E9B44C]/15 text-[#E9B44C] border-[#E9B44C]/30",
  draft: "bg-[#E9B44C]/15 text-[#E9B44C] border-[#E9B44C]/30",
  MOCK: "bg-sky-500/15 text-sky-400 border-sky-500/30",
  PLANNED: "bg-[#8B93A5]/15 text-[#8B93A5] border-[#8B93A5]/30",
  BLOCKED: "bg-[#FF5268]/15 text-[#FF5268] border-[#FF5268]/30",
  revoked: "bg-[#FF5268]/15 text-[#FF5268] border-[#FF5268]/30",
  cancelled: "bg-[#FF5268]/15 text-[#FF5268] border-[#FF5268]/30",
  error: "bg-[#FF5268]/15 text-[#FF5268] border-[#FF5268]/30",
  stopped: "bg-[#FF263F]/20 text-[#FF5268] border-[#FF263F]/40",
};

export function StatusBadge({ status }: StatusBadgeProps) {
  const cls = STYLES[status] || "bg-white/10 text-[#F4F5F8] border-white/15";
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider rounded border ${cls}`}>
      {status}
    </span>
  );
}
