import type { LucideIcon } from "lucide-react";

interface ResourceCardProps {
  title: string;
  value: string;
  subtitle: string;
  percent?: number;
  icon: LucideIcon;
  tone?: "accent" | "success" | "warning";
}

export function ResourceCard({ title, value, subtitle, percent, icon: Icon, tone = "accent" }: ResourceCardProps) {
  const barColor =
    tone === "success" ? "bg-[#30C98B]" : tone === "warning" ? "bg-[#E9B44C]" : "bg-[#FF263F]";
  return (
    <div className="glass-panel rounded-xl p-4 flex flex-col gap-2">
      <div className="flex items-center justify-between">
        <span className="text-xs uppercase tracking-wider text-[#8B93A5] font-medium">{title}</span>
        <Icon className="w-4 h-4 text-[#FF263F]" />
      </div>
      <div className="text-2xl font-semibold tracking-tight text-[#F4F5F8] font-mono">{value}</div>
      <div className="text-xs text-[#8B93A5] truncate">{subtitle}</div>
      {typeof percent === "number" && (
        <div className="h-1.5 w-full bg-white/5 rounded-full overflow-hidden mt-1">
          <div
            className={`h-full rounded-full transition-all duration-300 ${barColor}`}
            style={{ width: `${Math.min(100, Math.max(0, percent))}%` }}
          />
        </div>
      )}
    </div>
  );
}
