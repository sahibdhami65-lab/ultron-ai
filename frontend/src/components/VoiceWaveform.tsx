import { motion } from "framer-motion";

interface VoiceWaveformProps {
  active: boolean;
  reducedMotion?: boolean;
}

export function VoiceWaveform({ active, reducedMotion = false }: VoiceWaveformProps) {
  const bars = [0.35, 0.65, 1, 0.55, 0.85, 0.45, 0.9, 0.6, 0.35];
  return (
    <div className="flex items-center gap-1 h-6" aria-label={active ? "Listening" : "Voice idle"}>
      {bars.map((peak, i) => (
        <motion.span
          key={i}
          className="w-1 rounded-full bg-[#FF263F]"
          style={{ height: active ? `${peak * 22}px` : "4px", opacity: active ? 0.95 : 0.3 }}
          animate={
            active && !reducedMotion
              ? { height: ["5px", `${Math.max(8, peak * 24)}px`, "6px"] }
              : { height: active ? "12px" : "4px" }
          }
          transition={
            active && !reducedMotion
              ? { duration: 0.75 + (i % 3) * 0.15, repeat: Infinity, ease: "easeInOut", delay: i * 0.06 }
              : { duration: 0.2 }
          }
        />
      ))}
    </div>
  );
}
