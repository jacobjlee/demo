import { useState, FormEvent } from "react";

interface ChatDockProps {
  onSend: (message: string) => void | Promise<void>;
  placeholder?: string;
}

export default function ChatDock({ onSend, placeholder }: ChatDockProps) {
  const [message, setMessage] = useState("");
  const [isSending, setIsSending] = useState(false);

  const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const trimmedMessage = message.trim();

    if (!trimmedMessage || isSending) return;

    try {
      setIsSending(true);
      const maybePromise = onSend(trimmedMessage);
      if (maybePromise && typeof (maybePromise as any).then === "function") {
        await maybePromise;
      } else {
        // Ensure the spinner is visible for synchronous handlers
        await new Promise((resolve) => setTimeout(resolve, 400));
      }
      setMessage("");
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="fixed bottom-0 left-0 right-0 bg-white border-t border-gray-200 shadow-lg z-50">
      <div className="max-w-2xl mx-auto px-4 py-4">
        <form onSubmit={handleSubmit} className="flex gap-3">
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder={placeholder || "To customise, tell us your outfit preferences…"}
            className="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-violet-500 focus:border-transparent transition-colors"
            aria-label="Chat message input"
          />
          <button
            type="submit"
            disabled={!message.trim() || isSending}
            className="inline-flex items-center gap-2 rounded-md border border-violet-600 bg-violet-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-70"
            aria-label="Send message"
          >
            {isSending ? "Sending" : "Send"}
            {isSending && (
              <span
                className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent"
                aria-hidden
              />
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
