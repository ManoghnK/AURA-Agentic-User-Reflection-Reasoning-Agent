"use client";

import { useEffect, useRef, useState } from "react";
import { Info, Send } from "lucide-react";
import * as Tooltip from "@radix-ui/react-tooltip";
import { useChat } from "@/hooks/useChat";
import MessageBubble from "@/components/chat/MessageBubble";
import SummaryCard from "@/components/chat/SummaryCard";
import QuestionCard from "@/components/chat/QuestionCard";
import DraftCard from "@/components/chat/DraftCard";
import SkeletonMessage from "@/components/chat/SkeletonMessage";
import TiltCard from "@/components/motion/TiltCard";
import dynamic from "next/dynamic";

const BackgroundScene = dynamic(() => import("@/components/three/BackgroundScene"), { ssr: false });

export default function ChatContainer() {
  const { messages, askQuestion, status, topic, setTopic, submitTopic, postType, requestDraft, currentQuestion, awaitingAnswer, submitAnswer, currentInitialIndex, initialQuestions, followupCount, endChat, newChat, reinitForPostType } = useChat();
  const [input, setInput] = useState("");
  const inputRef = useRef<HTMLInputElement | null>(null);

  const onSend = () => {
    const text = input.trim();
    if (!text) return;
    // If no topic has been set yet, treat this as the topic submission
    if (!topic.trim()) {
      setTopic(text);
      submitTopic();
    } else if (awaitingAnswer && currentQuestion) {
      // We're answering the assistant's current question
      submitAnswer(text);
    } else {
      askQuestion(text);
    }
    setInput("");
  };

  // Keyboard shortcuts: Cmd/Ctrl+K to focus, Cmd/Ctrl+Enter to send
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      const meta = e.metaKey || e.ctrlKey;
      const key = e.key.toLowerCase();
      if (meta && key === "k") {
        e.preventDefault();
        inputRef.current?.focus();
      }
      if (meta && e.key === "Enter") {
        e.preventDefault();
        onSend();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
    // onSend is stable enough for this use; it reads latest input state
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Reinitialize flow when post type changes mid-conversation and a topic exists
  const lastPostTypeRef = useRef<string | null>(null);
  useEffect(() => {
    if (!topic.trim()) {
      lastPostTypeRef.current = postType;
      return;
    }
    if (lastPostTypeRef.current && lastPostTypeRef.current !== postType) {
      reinitForPostType(postType as any);
    }
    lastPostTypeRef.current = postType;
  }, [postType, topic, reinitForPostType]);

  return (
    <section className="main-area p-6">
      <div className="h-full flex flex-col gap-4 relative">
        <BackgroundScene />
        <div className="glass-card rounded-xl p-6 overflow-hidden flex-1 relative z-10">
          <div className="space-y-4">
            {messages.map((msg) => {
              if (msg.type === "summary")
                return (
                  <TiltCard key={msg.id} className="card-3d">
                    <SummaryCard summary={msg.content} details={msg.meta?.source_summaries} />
                  </TiltCard>
                );
              if (msg.type === "questions") return <QuestionCard key={msg.id} questions={msg.meta?.questions || []} />;
              if (msg.type === "draft")
                return (
                  <TiltCard key={msg.id} className="card-3d">
                    <DraftCard draft={msg.content} />
                  </TiltCard>
                );
              return <MessageBubble key={msg.id} message={msg} />;
            })}
            {status === "processing" && (
              <div className="space-y-2">
                <SkeletonMessage align="left" />
                <SkeletonMessage align="left" />
              </div>
            )}
          </div>
        </div>

        <div className="flex gap-2 items-center">
          {topic.trim() && (
            <span className="shrink-0 rounded-full px-2.5 py-1 text-xs bg-white/5 border border-white/10 text-white/70">
              {progressLabel(awaitingAnswer, (currentInitialIndex ?? -1) + 1, initialQuestions?.length || 3, followupCount)}
            </span>
          )}
          <input
            className="flex-1 rounded-lg bg-black/40 border border-white/10 px-4 py-3 outline-none focus:border-blue-500"
            placeholder={placeholderForType(postType, !!topic.trim(), awaitingAnswer, (currentInitialIndex ?? -1) + 1, initialQuestions?.length || 3, followupCount)}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && onSend()}
            disabled={status === "processing"}
            ref={inputRef}
          />
          {awaitingAnswer && (
            <span className="hidden md:inline text-xs text-white/60">Press Enter to submit</span>
          )}
          <Tooltip.Provider>
            <Tooltip.Root delayDuration={200}>
              <Tooltip.Trigger asChild>
                <button
                  className="rounded-md bg-white/10 hover:bg-white/20 p-2 text-sm"
                  aria-label="Keyboard shortcuts"
                >
                  <Info size={16} />
                </button>
              </Tooltip.Trigger>
              <Tooltip.Portal>
                <Tooltip.Content className="rounded-md bg-black/90 text-white/90 text-xs px-3 py-2 border border-white/10 shadow-lg" sideOffset={8}>
                  Cmd/Ctrl+K: focus • Cmd/Ctrl+Enter: send
                  <Tooltip.Arrow className="fill-black/90" />
                </Tooltip.Content>
              </Tooltip.Portal>
            </Tooltip.Root>
          </Tooltip.Provider>
          <button
            className="rounded-md bg-white/10 hover:bg-white/20 px-3 py-3 text-sm disabled:opacity-60"
            onClick={() => requestDraft()}
            disabled={status === "processing" || !topic.trim() || awaitingAnswer}
          >
            Draft
          </button>
          <button
            className="rounded-lg bg-blue-600 hover:bg-blue-500 px-4 py-3 text-sm font-medium flex items-center gap-2 disabled:opacity-60"
            onClick={onSend}
            disabled={status === "processing"}
          >
            <Send size={16} /> Send
          </button>
          <button
            className="rounded-md bg-white/10 hover:bg-white/20 px-3 py-3 text-sm"
            onClick={endChat}
          >
            End chat
          </button>
          <button
            className="rounded-md bg-white/10 hover:bg-white/20 px-3 py-3 text-sm"
            onClick={newChat}
          >
            New chat
          </button>
        </div>
      </div>
    </section>
  );
}

function placeholderForType(
  type: string,
  hasTopic: boolean,
  awaitingAnswer?: boolean,
  qIndex?: number,
  qTotal?: number,
  fuCount?: number
) {
  if (hasTopic && awaitingAnswer) {
    // fuCount: 0 => answering initial question; 1 or 2 => answering follow-up 1 or 2
    if (!fuCount || fuCount <= 0) {
      const idx = Math.max(1, qIndex || 1);
      const tot = Math.max(1, qTotal || 3);
      return `Answer Question ${idx}/${tot}…`;
    }
    if (fuCount === 1) return "Answer Follow-up 1/2…";
    if (fuCount === 2) return "Answer Follow-up 2/2…";
    return "Type your answer…";
  }
  if (hasTopic) return "Ask a follow-up or say 'generate draft'...";
  switch (type) {
    case "AI Trend / News":
      return "Topic for AI Trend / News, e.g., 'AI agents in 2025'";
    case "Career Learning":
      return "Paste the link of the learning resource (blog/article/doc)";
    case "Project Update":
      return "Paste the link to the project update (README/docs/blog)";
    case "Personal Insight":
      return "Topic for Personal Insight, e.g., 'Why consistency beats motivation'";
    default:
      return "What's your topic?";
  }
}

function progressLabel(
  awaitingAnswer?: boolean,
  qIndex?: number,
  qTotal?: number,
  fuCount?: number
) {
  if (!qIndex || !qTotal) return "";
  const q = `Q ${Math.max(1, qIndex)}/${Math.max(1, qTotal)}`;
  if (awaitingAnswer) {
    if (!fuCount || fuCount <= 0) return q;
    if (fuCount === 1) return `${q} • FU 1/2`;
    if (fuCount === 2) return `${q} • FU 2/2`;
  }
  return q;
}
