"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { useChatStore } from "@/store/chatStore";
import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";

export default function SettingsDrawer() {
  const useRemote = useChatStore((s) => s.useRemote);
  const highQuality = useChatStore((s) => s.highQuality);
  const setUseRemote = useChatStore((s) => s.setUseRemote);
  const setHighQuality = useChatStore((s) => s.setHighQuality);
  const newsApiKey = useChatStore((s) => s.newsApiKey);
  const githubToken = useChatStore((s) => s.githubToken);
  const setNewsApiKey = useChatStore((s) => s.setNewsApiKey);
  const setGithubToken = useChatStore((s) => s.setGithubToken);
  const [showNewsKey, setShowNewsKey] = useState(false);
  const [showGithubToken, setShowGithubToken] = useState(false);

  return (
    <Dialog.Root>
      <Dialog.Trigger asChild>
        <button className="rounded-md bg-white/10 hover:bg-white/20 px-3 py-2 text-sm">Open Settings</button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-black/60 backdrop-blur-sm z-[90]" />
        <Dialog.Content className="fixed right-0 top-0 h-dvh w-[360px] bg-[#0b0b0b]/95 border-l border-white/10 p-4 space-y-4 shadow-2xl z-[100]">
          <div className="flex items-center justify-between">
            <Dialog.Title className="text-base font-medium">Settings</Dialog.Title>
            <Dialog.Close asChild>
              <button className="rounded-md bg-white/10 hover:bg-white/20 px-2 py-1 text-sm">Close</button>
            </Dialog.Close>
          </div>

          <div className="space-y-3 text-sm">
            <div className="flex items-center justify-between bg-white/5 rounded-md px-3 py-2">
              <span>Remote compute</span>
              <input type="checkbox" checked={useRemote} onChange={(e) => setUseRemote(e.target.checked)} />
            </div>
            <div className="flex items-center justify-between bg-white/5 rounded-md px-3 py-2">
              <span>High-quality mode</span>
              <input type="checkbox" checked={highQuality} onChange={(e) => setHighQuality(e.target.checked)} />
            </div>
            <div className="space-y-1 bg-white/5 rounded-md px-3 py-2">
              <label className="text-xs text-white/70" htmlFor="newsapi-key">NewsAPI Key</label>
              <div className="relative">
                <input
                  id="newsapi-key"
                  className="w-full rounded-md bg-black/30 border border-white/10 px-3 py-2 pr-10 outline-none focus:border-blue-500"
                  placeholder="Paste your NewsAPI key"
                  value={newsApiKey}
                  onChange={(e) => setNewsApiKey(e.target.value)}
                  autoComplete="new-password"
                  type={showNewsKey ? "text" : "password"}
                />
                <button
                  type="button"
                  className="absolute right-2 top-1/2 -translate-y-1/2 text-white/70 hover:text-white/90"
                  onClick={() => setShowNewsKey((v) => !v)}
                  aria-label={showNewsKey ? "Hide NewsAPI key" : "Show NewsAPI key"}
                >
                  {showNewsKey ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>
            <div className="space-y-1 bg-white/5 rounded-md px-3 py-2">
              <label className="text-xs text-white/70" htmlFor="github-token">GitHub Token</label>
              <div className="relative">
                <input
                  id="github-token"
                  className="w-full rounded-md bg-black/30 border border-white/10 px-3 py-2 pr-10 outline-none focus:border-blue-500"
                  placeholder="Paste your GitHub token"
                  value={githubToken}
                  onChange={(e) => setGithubToken(e.target.value)}
                  autoComplete="new-password"
                  type={showGithubToken ? "text" : "password"}
                />
                <button
                  type="button"
                  className="absolute right-2 top-1/2 -translate-y-1/2 text-white/70 hover:text-white/90"
                  onClick={() => setShowGithubToken((v) => !v)}
                  aria-label={showGithubToken ? "Hide GitHub token" : "Show GitHub token"}
                >
                  {showGithubToken ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>
          </div>

          <p className="text-xs text-white/60">
            Remote compute prefers the remote LLM service when available. High-quality mode may be slower.
            Credentials are stored locally in your browser (localStorage) and sent to the backend only as headers.
          </p>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
