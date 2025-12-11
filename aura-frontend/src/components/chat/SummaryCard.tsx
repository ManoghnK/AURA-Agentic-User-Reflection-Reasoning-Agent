import { motion } from "framer-motion";
import { useState } from "react";
import { Copy, Check } from "lucide-react";

type Detail = { source: string; title?: string; url?: string; summary: string };

export default function SummaryCard({ summary, details }: { summary: string; details?: Detail[] }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(summary);
      setCopied(true);
      setTimeout(() => setCopied(false), 1200);
    } catch {}
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="rounded-lg p-4 bg-gradient-to-br from-blue-500/20 to-purple-500/20 border border-white/10"
    >
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-sm font-medium text-white/90">Summary</h3>
        <button
          className="rounded-md bg-white/10 hover:bg-white/20 px-2 py-1 text-xs flex items-center gap-1"
          onClick={handleCopy}
          aria-live="polite"
        >
          {copied ? <Check size={14} /> : <Copy size={14} />}
          {copied ? "Copied!" : "Copy"}
        </button>
      </div>
      <p className="text-sm text-white/80 whitespace-pre-wrap">{summary}</p>
      {details && details.length > 0 && (
        <div className="mt-3">
          <button
            className="text-xs text-blue-300 hover:text-blue-200 underline"
            onClick={() => setOpen(!open)}
          >
            {open ? "Hide sources" : `View sources (${details.length})`}
          </button>
          {open && (
            <ul className="mt-2 space-y-2">
              {details.slice(0, 8).map((d, i) => (
                <li key={i} className="text-xs text-white/80">
                  <span className="rounded bg-white/10 px-1.5 py-0.5 mr-2">{d.source}</span>
                  {d.url ? (
                    <a href={d.url} target="_blank" rel="noreferrer" className="underline mr-1">
                      {d.title || d.url}
                    </a>
                  ) : (
                    <span className="mr-1">{d.title}</span>
                  )}
                  <span className="block opacity-80 mt-1 whitespace-pre-wrap">{d.summary}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </motion.div>
  );
}
