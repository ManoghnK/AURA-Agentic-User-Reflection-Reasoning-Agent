import { useChatStore } from "@/store/chatStore";

export function useChat() {
  const topic = useChatStore((s) => s.topic);
  const postType = useChatStore((s) => s.postType);
  const status = useChatStore((s) => s.status);
  const error = useChatStore((s) => s.error);
  const messages = useChatStore((s) => s.messages);
  const currentInitialIndex = useChatStore((s) => s.currentInitialIndex);
  const initialQuestions = useChatStore((s) => s.initialQuestions);
  const followupCount = useChatStore((s) => s.followupCount);
  const currentQuestion = useChatStore((s) => s.currentQuestion);
  const awaitingAnswer = useChatStore((s) => s.awaitingAnswer);
  const setTopic = useChatStore((s) => s.setTopic);
  const setPostType = useChatStore((s) => s.setPostType);
  const submitTopic = useChatStore((s) => s.submitTopic);
  const askQuestion = useChatStore((s) => s.askQuestion);
  const submitAnswer = useChatStore((s) => s.submitAnswer);
  const requestDraft = useChatStore((s) => s.requestDraft);
  const requestRefine = useChatStore((s) => s.requestRefine);
  const endChat = useChatStore((s) => s.endChat);
  const newChat = useChatStore((s) => s.newChat);
  const reinitForPostType = useChatStore((s) => s.reinitForPostType);

  return {
    topic,
    postType,
    status,
    error,
    messages,
  currentInitialIndex,
  initialQuestions,
  followupCount,
    currentQuestion,
    awaitingAnswer,
    setTopic,
    setPostType,
    submitTopic,
    askQuestion,
    submitAnswer,
    requestDraft,
    requestRefine,
    endChat,
    newChat,
    reinitForPostType,
  };
}
