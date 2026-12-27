import { motion } from "framer-motion";

interface UltronCoreProps {
  active?: boolean;
  stopped?: boolean;
  listening?: boolean;
  reducedMotion?: boolean;
  size?: "sm" | "md" | "lg";
}

export function UltronCore({
  active = true,
  stopped = false,
  listening = false,
  reducedMotion = false,
  size = "md",
}: UltronCoreProps) {
  const dim = size === "sm" ? "w-24 h-24" : size === "lg" ? "w-56 h-56" : "w-40 h-40";
  const color = stopped ? "#E9B44C" : active ? "#FF263F" : "#8B93A5";
  const glow = stopped
    ? "rgba(233,180,76,0.35)"
    : active
      ? "rgba(255,38,63,0.45)"
      : "rgba(139,147,165,0.2)";

  return (
    <div className={`relative flex items-center justify-center ${dim} select-none`} aria-label="ULTRON AI Core">
      {/* Outer dashed telemetry ring */}
      <motion.svg
        viewBox="0 0 200 200"
        className="absolute inset-0 w-full h-full"
        animate={reducedMotion ? undefined : { rotate: 360 }}
        transition={{ duration: stopped ? 40 : 18, repeat: Infinity, ease: "linear" }}
      >
        <circle
          cx="100"
          cy="100"
          r="92"
          fill="none"
          stroke={color}
          strokeOpacity="0.28"
          strokeWidth="1.5"
          strokeDasharray="10 8"
        />
        <circle
          cx="100"
          cy="100"
          r="78"
          fill="none"
          stroke={color}
          strokeOpacity="0.45"
          strokeWidth="2"
          strokeDasharray="48 24 12 24"
        />
      </motion.svg>

      {/* Inner counter-rotating ring */}
      <motion.svg
        viewBox="0 0 200 200"
        className="absolute inset-0 w-full h-full"
        animate={reducedMotion ? undefined : { rotate: -360 }}
        transition={{ duration: listening ? 6 : 12, repeat: Infinity, ease: "linear" }}
      >
        <circle
          cx="100"
          cy="100"
          r="58"
          fill="none"
          stroke={color}
          strokeOpacity="0.65"
          strokeWidth="1.5"
          strokeDasharray="24 14"
        />
        <polygon
          points="100,48 145,126 55,126"
          fill="none"
          stroke={color}
          strokeOpacity="0.22"
          strokeWidth="1"
        />
      </motion.svg>

      {/* Central intelligence sphere */}
      <motion.div
        className="relative w-1/3 h-1/3 rounded-full flex items-center justify-center"
        style={{
          background: `radial-gradient(circle, ${color} 0%, #A61029 55%, #08090C 100%)`,
          boxShadow: `0 0 32px ${glow}, inset 0 0 12px rgba(255,255,255,0.4)`,
        }}
        animate={
          reducedMotion
            ? undefined
            : { scale: listening ? [1, 1.18, 1] : [1, 1.07, 1], opacity: stopped ? 0.65 : [0.88, 1, 0.88] }
        }
        transition={{ duration: listening ? 0.9 : 2.8, repeat: Infinity, ease: "easeInOut" }}
      >
        <div className="w-2.5 h-2.5 rounded-full bg-white/90" />
      </motion.div>
    </div>
  );
}
