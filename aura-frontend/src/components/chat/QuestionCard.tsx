"use client";

import { motion } from "framer-motion";
import { useChat } from "@/hooks/useChat";

export default function QuestionCard({ questions }: { questions: string[] }) {
  const { askQuestion } = useChat();
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="rounded-lg p-4 bg-white/5 border border-white/10"
    >
      <h3 className="text-sm font-medium mb-2 text-white/90">Follow-up questions</h3>
      <ul className="grid gap-2">
        {questions.map((q, i) => (
          <li key={i}>
            <button
              onClick={() => askQuestion(q)}
              className="w-full text-left rounded-md bg-white/5 hover:bg-white/10 px-3 py-2 text-sm"
            >
              {q}
            </button>
          </li>
        ))}
      </ul>
    </motion.div>
  );
}
