"use client";

import { useState, type ReactNode } from "react";
import { MessageSquare, History, Settings, FileText, Sparkles } from "lucide-react";
import { useChat } from "@/hooks/useChat";
import type { PostType } from "@/store/chatStore";
import SettingsDrawer from "@/components/settings/SettingsDrawer";
import PostHistory from "@/components/history/PostHistory";
import PostTypeButton from "@/components/sidebar/PostTypeButton";

export default function Sidebar() {
  const [active, setActive] = useState<"compose" | "history" | "settings">("compose");

  return (
    <aside className="sidebar p-4 space-y-4 glass-card h-dvh sticky top-0 flex flex-col">
      <div className="flex items-center gap-2">
        <Sparkles className="text-blue-400" />
        <h1 className="text-lg font-semibold tracking-wide">AURA</h1>
      </div>

      <nav className="grid grid-cols-3 gap-2 text-sm">
        <button
          className={`flex items-center justify-center gap-1 rounded-md px-2 py-1.5 transition-colors ${
            active === "compose" ? "bg-blue-600 text-white" : "bg-white/5 hover:bg-white/10"
          }`}
          onClick={() => setActive("compose")}
          aria-label="Compose"
        >
          <MessageSquare size={16} /> Compose
        </button>
        <button
          className={`flex items-center justify-center gap-1 rounded-md px-2 py-1.5 transition-colors ${
            active === "history" ? "bg-blue-600 text-white" : "bg-white/5 hover:bg-white/10"
          }`}
          onClick={() => setActive("history")}
          aria-label="History"
        >
          <History size={16} /> History
        </button>
        <button
          className={`flex items-center justify-center gap-1 rounded-md px-2 py-1.5 transition-colors ${
            active === "settings" ? "bg-blue-600 text-white" : "bg-white/5 hover:bg-white/10"
          }`}
          onClick={() => setActive("settings")}
          aria-label="Settings"
        >
          <Settings size={16} /> Settings
        </button>
      </nav>

  {active === "compose" && <ComposePanel />}
  {active === "history" && <HistoryPanel />}
  {active === "settings" && <SettingsPanel />}

      <div className="mt-auto text-xs text-white/50">v0.1 • Next.js + Tailwind</div>
    </aside>
  );
}

function ComposePanel() {
  const { postType, setPostType } = useChat();
  const types: { key: PostType; label: string; icon: ReactNode }[] = [
    { key: "AI Trend / News", label: "AI Trend / News", icon: <FileText size={14} /> },
    { key: "Career Learning", label: "Career Learning", icon: <FileText size={14} /> },
    { key: "Project Update", label: "Project Update", icon: <FileText size={14} /> },
    { key: "Personal Insight", label: "Personal Insight", icon: <FileText size={14} /> },
  ];

  return (
    <div className="space-y-3">
      <h2 className="text-sm font-medium uppercase tracking-wide text-white/70">Post Type</h2>
      <div className="flex flex-col gap-2">
        {types.map((t) => (
          <PostTypeButton key={t.key} active={postType === t.key} onClick={() => setPostType(t.key)} className="w-full justify-start">
            {t.icon}
            {t.label}
          </PostTypeButton>
        ))}
      </div>

      <p className="text-xs text-white/50">
        Set your post type here. Then type your topic in the main chat input to begin.
      </p>
    </div>
  );
}

function HistoryPanel() {
  return (
    <div className="space-y-2 text-sm">
      <p className="text-white/60">Recent drafts</p>
      <PostHistory />
    </div>
  );
}

function SettingsPanel() {
  return (
    <div className="space-y-3 text-sm">
      <h2 className="text-sm font-medium uppercase tracking-wide text-white/70">Settings</h2>
      <SettingsDrawer />
      <p className="text-xs text-white/50">Open the Settings drawer to configure preferences.</p>
    </div>
  );
}
