import { motion } from "framer-motion";
import type { ReactNode } from "react";

export default function PostTypeButton({
  active,
  onClick,
  children,
  className,
}: {
  active: boolean;
  onClick: () => void;
  children: ReactNode;
  className?: string;
}) {
  return (
    <motion.button
      whileTap={{ scale: 0.98 }}
      whileHover={{ y: -1 }}
      onClick={onClick}
      className={`flex items-center gap-1 rounded-md px-3 py-1.5 text-sm transition-colors ${
        active ? "bg-blue-500/90 text-white" : "bg-white/5 hover:bg-white/10"
      } ${className || "w-full justify-start"}`}
    >
      {children}
    </motion.button>
  );
}
