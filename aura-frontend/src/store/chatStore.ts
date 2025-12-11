import { create } from "zustand";
import { answerQuestion, generateDraft, processTopic, refineDraft, ReflectionItem } from "@/lib/api";

export type MessageType = "text" | "summary" | "questions" | "draft";
export type Role = "user" | "assistant";

export interface Message {
  id: string;
  role: Role;
  type: MessageType;
  content: string;
  meta?: any;
}

export type PostType =
  | "AI Trend / News"
  | "Career Learning"
  | "Project Update"
  | "Personal Insight";

type Status = "idle" | "processing" | "ready" | "error";

interface ChatState {
  topic: string;
  postType: PostType;
  status: Status;
  error?: string;
  messages: Message[];
  history: { id: string; topic: string; date: string; draft?: string }[];
  useRemote: boolean;
  highQuality: boolean;
  newsApiKey: string;
  githubToken: string;
  // Q&A flow state
  initialQuestions: string[];
  currentInitialIndex: number; // 0..2
  followupCount: number; // 0..2 per initial question
  currentQuestion: string | null; // question awaiting user's answer
  awaitingAnswer: boolean;
  reflectionHistory: ReflectionItem[];
  sessionId?: string;
  setTopic: (t: string) => void;
  setPostType: (t: PostType) => void;
  setUseRemote: (v: boolean) => void;
  setHighQuality: (v: boolean) => void;
  setNewsApiKey: (k: string) => void;
  setGithubToken: (k: string) => void;
  reset: () => void;
  endChat: () => void;
  newChat: () => void;
  reinitForPostType: (t: PostType) => Promise<void>;
  submitTopic: () => Promise<void>;
  askQuestion: (q: string) => Promise<void>; // free-form chat (optional)
  submitAnswer: (answer: string) => Promise<void>; // answers to currentQuestion
  requestDraft: () => Promise<void>;
  requestRefine: (feedback: string) => Promise<void>;
  autoExploreAndDraft: () => Promise<void>; // deprecated by submitAnswer flow but retained for compatibility
}

function id() {
  return Math.random().toString(36).slice(2);
}

export const useChatStore = create<ChatState>((set, get) => ({
  topic: "",
  postType: "AI Trend / News",
  status: "idle",
  history: [],
  useRemote: (process.env.NEXT_PUBLIC_USE_REMOTE_COMPUTE || "false").toLowerCase() === "true",
  highQuality: false,
  newsApiKey: typeof window !== "undefined" ? localStorage.getItem("AURA_NEWSAPI_KEY") || "" : "",
  githubToken: typeof window !== "undefined" ? localStorage.getItem("AURA_GITHUB_TOKEN") || "" : "",
  initialQuestions: [],
  currentInitialIndex: -1,
  followupCount: 0,
  currentQuestion: null,
  awaitingAnswer: false,
  reflectionHistory: [],
  messages: [
    { id: id(), role: "assistant", type: "text", content: "Hi! What topic do you want to write about today?" },
  ],
  setTopic: (t) => set({ topic: t }),
  setPostType: (t) => set({ postType: t }),
  setUseRemote: (v) => set({ useRemote: v }),
  setHighQuality: (v) => set({ highQuality: v }),
  setNewsApiKey: (k) => {
    if (typeof window !== "undefined") localStorage.setItem("AURA_NEWSAPI_KEY", k);
    set({ newsApiKey: k });
  },
  setGithubToken: (k) => {
    if (typeof window !== "undefined") localStorage.setItem("AURA_GITHUB_TOKEN", k);
    set({ githubToken: k });
  },
  reset: () =>
    set({
      topic: "",
      postType: "AI Trend / News",
      status: "idle",
      error: undefined,
      history: [],
      initialQuestions: [],
      currentInitialIndex: -1,
      followupCount: 0,
      currentQuestion: null,
      awaitingAnswer: false,
      reflectionHistory: [],
  sessionId: undefined,
      messages: [
        { id: id(), role: "assistant", type: "text", content: "Hi! What topic do you want to write about today?" },
      ],
    }),
  endChat: () => {
    // End current chat session gracefully
    set({ awaitingAnswer: false, currentQuestion: null });
    set((s) => ({ messages: [...s.messages, { id: id(), role: "assistant", type: "text", content: "Chat ended. You can start a new topic anytime." }] }));
  },
  newChat: () => {
    // Reset everything for a fresh chat
    get().reset();
  },
  reinitForPostType: async (t: PostType) => {
    // Change post type mid-conversation and restart the process for the selected type
    const { topic } = get();
    set({ postType: t });
    if (!topic.trim()) return;
    // Reset session-scoped state but keep the topic text
    set({
      initialQuestions: [],
      currentInitialIndex: -1,
      followupCount: 0,
      currentQuestion: null,
      awaitingAnswer: false,
      reflectionHistory: [],
      sessionId: undefined,
      status: "processing",
      error: undefined,
    });
    const isUrl = (s: string) => /^(https?:\/\/)[^\s]+$/i.test(s);
    try {
      const payload: any = { topic, type: t };
      if ((t === "Career Learning" || t === "Project Update") && isUrl(topic)) {
        payload.url = topic;
      }
      const res = await processTopic(payload);
      const initialQs = (res.questions || []).slice(0, 3);
      const firstQ = initialQs[0];
      set((s) => ({
        sessionId: res.session_id,
        initialQuestions: initialQs,
        currentInitialIndex: firstQ ? 0 : -1,
        followupCount: 0,
        currentQuestion: firstQ || null,
        awaitingAnswer: !!firstQ,
        reflectionHistory: initialQs.map((q) => ({ question: q, answer: "", follow_ups: [] })),
        messages: [
          ...s.messages,
          { id: id(), role: "assistant" as const, type: "summary" as const, content: res.summary, meta: { source_summaries: res.source_summaries || [] } },
          ...(firstQ
            ? [
                {
                  id: id(),
                  role: "assistant" as const,
                  type: "text" as const,
                  content: firstQ,
                },
              ]
            : []),
        ],
        status: "ready",
      }));
    } catch (e: any) {
      set({ status: "error", error: e?.message || String(e) });
    }
  },
  submitTopic: async () => {
    const { topic, postType } = get();
    if (!topic.trim()) return;
    // For Career Learning and Project Update, require a URL to extract content
    const isUrl = (s: string) => /^(https?:\/\/)[^\s]+$/i.test(s);
    if ((postType === "Career Learning" || postType === "Project Update") && !isUrl(topic)) {
      set({ status: "error", error: "Please paste a valid URL for this post type." });
      return;
    }
    set((s) => ({ messages: [...s.messages, { id: id(), role: "user", type: "text", content: topic }], status: "processing", error: undefined }));
    try {
      const isUrl = (s: string) => /^(https?:\/\/)[^\s]+$/i.test(s);
      const payload: any = { topic, type: postType };
      if (postType === "Career Learning" && isUrl(topic)) {
        payload.url = topic;
      } else if (postType === "Project Update" && isUrl(topic)) {
        payload.github_repo = topic;
      }
      const res = await processTopic(payload);
      const initialQs = (res.questions || []).slice(0, 3);
      // Post summary and ask the first question separately (not in the same cell)
      const firstQ = initialQs[0];
      set((s) => ({
        sessionId: res.session_id,
        initialQuestions: initialQs,
        currentInitialIndex: 0,
        followupCount: 0,
        currentQuestion: firstQ || null,
        awaitingAnswer: !!firstQ,
        reflectionHistory: initialQs.map((q) => ({ question: q, answer: "", follow_ups: [] })),
        messages: [
          ...s.messages,
          { id: id(), role: "assistant" as const, type: "summary" as const, content: res.summary, meta: { source_summaries: res.source_summaries || [] } },
          ...(firstQ
            ? [
                {
                  id: id(),
                  role: "assistant" as const,
                  type: "text" as const,
                  content: firstQ,
                },
              ]
            : []),
        ],
        status: "ready",
      }));
    } catch (e: any) {
      set({ status: "error", error: e?.message || String(e) });
    }
  },
  askQuestion: async (q: string) => {
    set((s) => ({ messages: [...s.messages, { id: id(), role: "user", type: "text", content: q }], status: "processing", error: undefined }));
    try {
      const res = await answerQuestion(q);
      set((s) => ({ messages: [...s.messages, { id: id(), role: "assistant", type: "text", content: res.answer }], status: "ready" }));
    } catch (e: any) {
      set({ status: "error", error: e?.message || String(e) });
    }
  },
  submitAnswer: async (answer: string) => {
    const { currentQuestion, followupCount, currentInitialIndex, initialQuestions, reflectionHistory, sessionId } = get();
    if (!currentQuestion) return;
    // Record user's answer
    set((s) => ({
      messages: [...s.messages, { id: id(), role: "user" as const, type: "text" as const, content: answer }],
      status: "processing",
      awaitingAnswer: false,
    }));
    try {
      // Store the answer into reflection history
      if (currentInitialIndex >= 0) {
        if (followupCount === 0) {
          // main answer
          const rh = [...reflectionHistory];
          if (rh[currentInitialIndex]) rh[currentInitialIndex].answer = answer;
          set({ reflectionHistory: rh });
        } else {
          // follow-up answers; index is followupCount-1
          const idx = followupCount - 1;
          const rh = [...reflectionHistory];
          if (rh[currentInitialIndex]) {
            const fu = rh[currentInitialIndex].follow_ups || [];
            if (fu[idx]) fu[idx] = { ...fu[idx], answer };
            rh[currentInitialIndex].follow_ups = fu;
          }
          set({ reflectionHistory: rh });
        }
      }

      // If we still need follow-ups for this initial question, generate and ask one at a time
      if (followupCount < 2) {
        try {
          const follow = await processTopic(sessionId ? { topic: answer, session_id: sessionId } : answer);
          const followUps = (follow.questions || []).filter(Boolean);
          const nextFU = followUps[0];
          if (nextFU) {
            const fuIndex = followupCount + 1; // 1 or 2
            // Record follow-up question text into history at the correct slot
            const rh = [...get().reflectionHistory];
            if (currentInitialIndex >= 0) {
              const fu = rh[currentInitialIndex].follow_ups || [];
              // ensure size
              while (fu.length < fuIndex) fu.push({ question: "", answer: "" });
              fu[fuIndex - 1] = { question: nextFU, answer: "" };
              rh[currentInitialIndex].follow_ups = fu;
            }

            set({
              messages: [
                ...get().messages,
                {
                  id: id(),
                  role: "assistant" as const,
                  type: "text" as const,
                  content: nextFU,
                },
              ],
              currentQuestion: nextFU,
              followupCount: followupCount + 1,
              awaitingAnswer: true,
              status: "ready",
              reflectionHistory: rh,
            });
            return;
          }
        } catch {
          // fall through to move on if follow-ups fail
        }
      }

      // If no follow-up asked (either none available or we reached 2), move to next initial or finish
      if (followupCount >= 2 || currentInitialIndex >= 0) {
        const nextIndex = currentInitialIndex + 1;
        if (nextIndex < initialQuestions.length) {
          const nextQ = initialQuestions[nextIndex];
          set({
            messages: [
              ...get().messages,
              {
                id: id(),
                role: "assistant" as const,
                type: "text" as const,
                content: nextQ,
              },
            ],
            currentInitialIndex: nextIndex,
            followupCount: 0,
            currentQuestion: nextQ,
            awaitingAnswer: true,
            status: "ready",
          });
          return;
        }
      }

      // All initials done -> generate draft
      const { topic, postType, reflectionHistory: rh } = get();
      const draftRes = await generateDraft({ topic, type: postType, reflections: rh });
      set((s) => ({
        messages: [...s.messages, { id: id(), role: "assistant" as const, type: "draft" as const, content: draftRes.draft }],
        history: [
          { id: id(), topic, date: new Date().toISOString(), draft: draftRes.draft },
          ...s.history,
        ],
        currentQuestion: null,
        awaitingAnswer: false,
        status: "ready",
      }));
    } catch (e: any) {
      set({ status: "error", error: e?.message || String(e) });
    }
  },
  requestDraft: async () => {
    const { topic, postType, reflectionHistory: rh } = get();
    set((s) => ({ messages: [...s.messages, { id: id(), role: "user", type: "text", content: `Generate a ${postType} draft` }], status: "processing", error: undefined }));
    try {
      const res = await generateDraft({ topic, type: postType, reflections: rh });
      set((s) => ({
        messages: [...s.messages, { id: id(), role: "assistant", type: "draft", content: res.draft }],
        history: [
          { id: id(), topic, date: new Date().toISOString(), draft: res.draft },
          ...s.history,
        ],
        status: "ready",
      }));
    } catch (e: any) {
      set({ status: "error", error: e?.message || String(e) });
    }
  },
  requestRefine: async (feedback: string) => {
    set((s) => ({ messages: [...s.messages, { id: id(), role: "user", type: "text", content: `Refine: ${feedback}` }], status: "processing", error: undefined }));
    try {
      const lastDraft = get().messages.findLast?.((m) => m.type === "draft");
      const res = await refineDraft({ draft: lastDraft?.content || "", feedback });
      set((s) => ({
        messages: [...s.messages, { id: id(), role: "assistant", type: "draft", content: res.draft }],
        status: "ready",
      }));
    } catch (e: any) {
      set({ status: "error", error: e?.message || String(e) });
    }
  },
  autoExploreAndDraft: async () => {
    try {
      // Deprecated path retained for compatibility; prefer submitAnswer-driven flow
      const { topic, postType } = get();
      const draftRes = await generateDraft({ topic, type: postType });
      set((s) => ({
        messages: [...s.messages, { id: id(), role: "assistant", type: "draft", content: draftRes.draft }],
        history: [
          { id: id(), topic, date: new Date().toISOString(), draft: draftRes.draft },
          ...s.history,
        ],
      }));
    } catch (e: any) {
      set({ status: "error", error: e?.message || String(e) });
    }
  },
}));
