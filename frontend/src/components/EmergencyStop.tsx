import { OctagonX, RotateCcw } from "lucide-react";

interface EmergencyStopProps {
  active: boolean;
  busy?: boolean;
  onTrigger: () => void;
  onReset: () => void;
}

export function EmergencyStop({ active, busy = false, onTrigger, onReset }: EmergencyStopProps) {
  if (active) {
    return (
      <button
        type="button"
        disabled={busy}
        onClick={onReset}
        className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-[#E9B44C]/20 border border-[#E9B44C]/60 text-[#E9B44C] hover:bg-[#E9B44C]/30 text-xs font-bold uppercase tracking-wider transition"
      >
        <RotateCcw className="w-4 h-4" />
        Resume System
      </button>
    );
  }
  return (
    <button
      type="button"
      disabled={busy}
      onClick={onTrigger}
      className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-[#FF263F] hover:bg-[#A61029] text-white text-xs font-bold uppercase tracking-wider shadow-lg shadow-[#FF263F]/25 transition"
      title="Immediately halt all tasks, automation, speech, and capture"
    >
      <OctagonX className="w-4 h-4" />
      Emergency Stop
    </button>
  );
}
