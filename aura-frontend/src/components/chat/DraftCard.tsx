"use client";

import { motion } from "framer-motion";
import { useState } from "react";
import { useChat } from "@/hooks/useChat";
import { Copy, RefreshCw, Check } from "lucide-react";

export default function DraftCard({ draft }: { draft: string }) {
  const { requestRefine, requestDraft, status } = useChat();
  const [feedback, setFeedback] = useState("");
  const [copied, setCopied] = useState(false);

  const onRefine = async () => {
    const text = feedback.trim();
    if (!text) return;
    await requestRefine(text);
    setFeedback("");
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="rounded-lg p-4 bg-green-500/10 border border-green-400/20 space-y-3"
    >
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-sm font-medium text-white/90">Draft</h3>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-2">
            <button
              className="rounded-md bg-white/10 hover:bg-white/20 px-2 py-1 text-xs flex items-center gap-1"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(draft);
                  setCopied(true);
                  setTimeout(() => setCopied(false), 1200);
                } catch {}
              }}
              aria-live="polite"
            >
              {copied ? <Check size={14} /> : <Copy size={14} />}
              {copied ? "Copied!" : "Copy"}
            </button>
          </div>
          <button
            className="rounded-md bg-white/10 hover:bg-white/20 px-2 py-1 text-xs flex items-center gap-1 disabled:opacity-60"
            onClick={() => requestDraft()}
            disabled={status === "processing"}
          >
            <RefreshCw size={14} /> Regenerate
          </button>
        </div>
      </div>
      <pre className="whitespace-pre-wrap text-sm text-white/85 font-sans">{draft}</pre>
      <div className="flex gap-2 pt-1">
        <input
          className="flex-1 rounded-md bg-black/30 border border-white/10 px-3 py-2 outline-none focus:border-blue-500"
          placeholder="Refine suggestions (e.g., more hooks, punchier opening)"
          value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && onRefine()}
          disabled={status === "processing"}
        />
        <button
          className="rounded-md bg-blue-600 hover:bg-blue-500 px-3 py-2 text-sm font-medium disabled:opacity-60"
          onClick={onRefine}
          disabled={status === "processing"}
        >
          Refine
        </button>
      </div>
    </motion.div>
  );
}
