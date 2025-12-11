import { useChatStore } from "@/store/chatStore";

export default function PostHistory() {
  const history = useChatStore((s) => s.history);
  if (!history.length) {
    return <div className="text-sm text-white/60">No drafts yet.</div>;
  }
  return (
    <ul className="space-y-1">
      {history.map((h) => (
        <li key={h.id} className="flex items-center justify-between rounded-md bg-white/5 px-3 py-2">
          <span className="truncate max-w-[70%]" title={h.topic}>{h.topic}</span>
          <span className="text-white/40 text-xs">{new Date(h.date).toLocaleDateString()}</span>
        </li>
      ))}
    </ul>
  );
}
