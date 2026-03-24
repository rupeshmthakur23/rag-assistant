import React, { useState, useRef, useEffect } from "react";
import type { Message } from "./types";
import { askQuestion } from "./api";
import SourceViewer from "./SourceViewer";

export default function ChatInterface() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const q = input.trim();
    if (!q || loading) return;

    const userMsg: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: q,
      timestamp: Date.now(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const res = await askQuestion(q);
      const assistantMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: res.answer,
        sources: res.sources,
        model: res.model,
        timestamp: Date.now(),
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      const errorMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: `Error: ${err.message}. Make sure the backend is running and the index has been built.`,
        timestamp: Date.now(),
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={styles.wrapper}>
      {/* Messages */}
      <div style={styles.messageArea}>
        {messages.length === 0 && (
          <div style={styles.empty}>
            <div style={styles.emptyIcon}>⟐</div>
            <div style={styles.emptyTitle}>RAG Assistant</div>
            <div style={styles.emptyHint}>
              Ask a question about the ingested documents.
              <br />
              Answers are grounded in retrieved context with citations.
            </div>
          </div>
        )}
        {messages.map((msg) => (
          <div
            key={msg.id}
            style={{
              ...styles.bubble,
              ...(msg.role === "user" ? styles.userBubble : styles.assistantBubble),
            }}
          >
            <div style={styles.roleLabel}>
              {msg.role === "user" ? "You" : "Assistant"}
              {msg.model && (
                <span style={styles.modelTag}>{msg.model}</span>
              )}
            </div>
            <div style={styles.content}>{msg.content}</div>
            {msg.sources && <SourceViewer sources={msg.sources} />}
          </div>
        ))}
        {loading && (
          <div style={{ ...styles.bubble, ...styles.assistantBubble }}>
            <div style={styles.loader}>
              <span style={styles.dot} />
              <span style={{ ...styles.dot, animationDelay: "0.15s" }} />
              <span style={{ ...styles.dot, animationDelay: "0.3s" }} />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} style={styles.inputBar}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your documents…"
          style={styles.input}
          disabled={loading}
        />
        <button
          type="submit"
          style={{
            ...styles.sendBtn,
            opacity: input.trim() && !loading ? 1 : 0.4,
          }}
          disabled={!input.trim() || loading}
        >
          ↵
        </button>
      </form>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  wrapper: {
    display: "flex",
    flexDirection: "column",
    height: "100%",
  },
  messageArea: {
    flex: 1,
    overflowY: "auto",
    padding: "24px 0",
    display: "flex",
    flexDirection: "column",
    gap: 16,
  },
  empty: {
    flex: 1,
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    opacity: 0.5,
  },
  emptyIcon: {
    fontSize: 40,
    fontFamily: "'Instrument Serif', serif",
    color: "var(--accent)",
  },
  emptyTitle: {
    fontFamily: "'Instrument Serif', serif",
    fontSize: 24,
    color: "var(--text-primary)",
  },
  emptyHint: {
    fontSize: 14,
    color: "var(--text-tertiary)",
    textAlign: "center",
    lineHeight: 1.6,
  },
  bubble: {
    padding: "14px 18px",
    borderRadius: 12,
    maxWidth: "85%",
    lineHeight: 1.6,
  },
  userBubble: {
    alignSelf: "flex-end",
    background: "var(--accent)",
    color: "#fff",
    borderBottomRightRadius: 4,
  },
  assistantBubble: {
    alignSelf: "flex-start",
    background: "var(--surface-2)",
    color: "var(--text-primary)",
    border: "1px solid var(--border)",
    borderBottomLeftRadius: 4,
  },
  roleLabel: {
    fontFamily: "'DM Mono', monospace",
    fontSize: 11,
    textTransform: "uppercase" as const,
    letterSpacing: "0.06em",
    marginBottom: 6,
    opacity: 0.6,
    display: "flex",
    alignItems: "center",
    gap: 8,
  },
  modelTag: {
    fontSize: 10,
    background: "rgba(255,255,255,0.1)",
    padding: "1px 6px",
    borderRadius: 4,
  },
  content: {
    fontSize: 15,
    whiteSpace: "pre-wrap" as const,
  },
  inputBar: {
    display: "flex",
    gap: 8,
    padding: "16px 0 0",
    borderTop: "1px solid var(--border)",
  },
  input: {
    flex: 1,
    fontFamily: "'DM Sans', sans-serif",
    fontSize: 15,
    padding: "12px 16px",
    borderRadius: 10,
    border: "1px solid var(--border)",
    background: "var(--surface-2)",
    color: "var(--text-primary)",
    outline: "none",
    transition: "border-color 0.2s",
  },
  sendBtn: {
    fontFamily: "'DM Mono', monospace",
    fontSize: 18,
    width: 48,
    height: 48,
    borderRadius: 10,
    border: "none",
    background: "var(--accent)",
    color: "#fff",
    cursor: "pointer",
    transition: "opacity 0.2s",
  },
  loader: {
    display: "flex",
    gap: 4,
    padding: "4px 0",
  },
  dot: {
    width: 7,
    height: 7,
    borderRadius: "50%",
    background: "var(--text-tertiary)",
    animation: "pulse 0.6s ease-in-out infinite alternate",
  },
};
