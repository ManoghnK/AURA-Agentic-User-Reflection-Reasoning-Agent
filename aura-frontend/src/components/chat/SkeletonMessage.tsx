import { motion } from "framer-motion";

export default function SkeletonMessage({ align = "left" as const }) {
  const justify = align === "left" ? "justify-start" : "justify-end";
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className={`flex ${justify}`}>
      <div className="h-10 w-56 rounded-lg bg-white/10 overflow-hidden relative">
        <div className="absolute inset-0 -translate-x-full animate-[shimmer_1.2s_infinite] bg-gradient-to-r from-transparent via-white/10 to-transparent" />
      </div>
      <style jsx global>{`
        @keyframes shimmer {
          100% { transform: translateX(100%); }
        }
      `}</style>
    </motion.div>
  );
}
