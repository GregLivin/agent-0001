
"use client";

import { apiFetch } from "../../lib/api";

import { useCallback, useEffect, useRef, useState } from "react";

const API =
  process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8000";

type Conversation = {
  id: number;
  title?: string;
  created_at?: string;
  updated_at?: string;
};

type Message = {
  id: number;
  conversation_id: number;
  role: "user" | "assistant" | "system";
  content: string;
  created_at?: string;
};

type SpeechRecognitionResultEvent = {
  results: ArrayLike<
    ArrayLike<{
      transcript: string;
    }>
  >;
};

type SpeechRecognitionLike = {
  lang: string;
  interimResults: boolean;
  onresult: ((event: SpeechRecognitionResultEvent) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
};

type SpeechWindow = Window & {
  SpeechRecognition?: new () => SpeechRecognitionLike;
  webkitSpeechRecognition?: new () => SpeechRecognitionLike;
};

export default function AgentChat() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [listening, setListening] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  const loadMessages = useCallback(async (id: number) => {
    const response = await apiFetch(
      `${API}/api/conversations/${id}/messages?limit=100`
    );

    if (!response.ok) {
      throw new Error("Could not load this conversation.");
    }

    const data = await response.json();
    setMessages(Array.isArray(data) ? data : []);
  }, []);

  const loadHistory = useCallback(async () => {
    setLoadingHistory(true);
    setError("");

    try {
      const response = await apiFetch(`${API}/api/conversations?limit=50`);

      if (!response.ok) {
        throw new Error("Could not load conversation history.");
      }

      const data = await response.json();
      const items: Conversation[] = Array.isArray(data)
        ? data
        : Array.isArray(data?.value)
          ? data.value
          : [];

      setConversations(items);

      if (items.length > 0) {
        const latest = items[0];
        setConversationId(latest.id);
        await loadMessages(latest.id);
      } else {
        setConversationId(null);
        setMessages([]);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to Agent-0001."
      );
    } finally {
      setLoadingHistory(false);
    }
  }, [loadMessages]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  function startNewConversation() {
    setConversationId(null);
    setMessages([]);
    setDraft("");
    setError("");
  }

  async function chooseConversation(id: number) {
    setError("");
    setConversationId(id);

    try {
      await loadMessages(id);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not open conversation."
      );
    }
  }

  async function sendMessage(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const message = draft.trim();
    if (!message || sending) return;

    setSending(true);
    setError("");
    setDraft("");

    const temporaryMessage: Message = {
      id: Date.now(),
      conversation_id: conversationId ?? 0,
      role: "user",
      content: message,
    };

    setMessages((previous) => [...previous, temporaryMessage]);

    try {
      const response = await apiFetch(`${API}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          conversation_id: conversationId,
          message,
        }),
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Agent request failed (${response.status}): ${errorText}`);
      }

      const data = await response.json();
      const newId = data?.conversation?.id;

      if (typeof newId === "number") {
        setConversationId(newId);
      }

      if (data?.user_message && data?.assistant_message) {
        setMessages((previous) => [
          ...previous.filter((item) => item.id !== temporaryMessage.id),
          data.user_message,
          data.assistant_message,
        ]);
      } else if (typeof newId === "number") {
        await loadMessages(newId);
      }

      const historyResponse = await apiFetch(`${API}/api/conversations?limit=50`);
      if (historyResponse.ok) {
        const history = await historyResponse.json();
        const items: Conversation[] = Array.isArray(history)
          ? history
          : Array.isArray(history?.value)
            ? history.value
            : [];
        setConversations(items);
      }
    } catch (err) {
      setMessages((previous) =>
        previous.filter((item) => item.id !== temporaryMessage.id)
      );
      setDraft(message);
      setError(
        err instanceof Error ? err.message : "Message could not be sent."
      );
    } finally {
      setSending(false);
    }
  }

  function toggleTalk() {
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      return;
    }

    const speechWindow = window as SpeechWindow;
    const SpeechRecognitionConstructor =
      speechWindow.SpeechRecognition ||
      speechWindow.webkitSpeechRecognition;

    if (!SpeechRecognitionConstructor) {
      setError(
        "Speech-to-text is not supported in this browser. Try Microsoft Edge or Chrome."
      );
      return;
    }

    const recognition = new SpeechRecognitionConstructor();
    recognition.lang = "en-US";
    recognition.interimResults = false;

    recognition.onresult = (event) => {
      const transcript = event.results[0]?.[0]?.transcript;
      if (transcript) {
        setDraft((previous) =>
          previous ? `${previous} ${transcript}` : transcript
        );
      }
    };

    recognition.onerror = () => {
      setError("Voice input stopped. Please try again.");
      setListening(false);
    };

    recognition.onend = () => {
      setListening(false);
      recognitionRef.current = null;
    };

    recognitionRef.current = recognition;
    setError("");
    setListening(true);

    try {
      recognition.start();
    } catch {
      setListening(false);
      setError("Could not start voice input. Please try again.");
    }
  }

  return (
    <section className="panel agent-chat">
      <div className="agent-chat-header">
        <div>
          <p className="eyebrow">FOUNDER MESSENGER</p>
          <h2>Agent-0001</h2>
          <p className="muted small">
            Direct communication with your personal AI agent
          </p>
        </div>

        <div className="agent-chat-status">
          <span className="agent-chat-status-dot" />
          Local agent
        </div>
      </div>

      <div className="agent-chat-toolbar">
        <label className="agent-chat-history-label">
          Conversation history
          <select
            value={conversationId ?? ""}
            onChange={(event) => {
              const id = Number(event.target.value);
              if (id) void chooseConversation(id);
            }}
            disabled={loadingHistory || conversations.length === 0}
          >
            {conversations.length === 0 && (
              <option value="">No saved conversations</option>
            )}
            {conversations.map((conversation) => (
              <option key={conversation.id} value={conversation.id}>
                {conversation.title || `Conversation #${conversation.id}`}
              </option>
            ))}
          </select>
        </label>

        <button
          type="button"
          className="agent-chat-new-button"
          onClick={startNewConversation}
        >
          + New chat
        </button>
      </div>

      <div className="agent-chat-messages" aria-live="polite">
        {loadingHistory ? (
          <div className="agent-chat-empty">Loading conversation history...</div>
        ) : messages.length === 0 ? (
          <div className="agent-chat-welcome">
            <div className="agent-chat-avatar">01</div>
            <h3>Agent-0001 is ready.</h3>
            <p>
              Send a message to begin. Your conversations are saved by the
              local Agent-0001 backend.
            </p>
          </div>
        ) : (
          messages
            .filter((message) => message.role !== "system")
            .map((message) => (
              <div
                key={message.id}
                className={`agent-chat-message ${
                  message.role === "user" ? "is-user" : "is-agent"
                }`}
              >
                <span className="agent-chat-message-label">
                  {message.role === "user" ? "FOUNDER" : "AGENT-0001"}
                </span>
                <div className="agent-chat-bubble">{message.content}</div>
              </div>
            ))
        )}

        {sending && (
          <div className="agent-chat-message is-agent">
            <span className="agent-chat-message-label">AGENT-0001</span>
            <div className="agent-chat-bubble agent-chat-thinking">
              <span />
              <span />
              <span />
              <small>Working on your message...</small>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {error && <p className="agent-chat-error">{error}</p>}

      <form className="agent-chat-form" onSubmit={sendMessage}>
        <textarea
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Message Agent-0001..."
          rows={2}
          disabled={sending}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              event.currentTarget.form?.requestSubmit();
            }
          }}
        />

        <div className="agent-chat-actions">
          <button
            type="button"
            className={`agent-chat-talk-button ${listening ? "is-listening" : ""}`}
            onClick={toggleTalk}
            disabled={sending}
          >
            {listening ? "Stop listening" : "Talk"}
          </button>

          <span className="agent-chat-hint">Enter to send · Shift+Enter for a new line</span>

          <button
            type="submit"
            className="agent-chat-send-button"
            disabled={sending || !draft.trim()}
          >
            {sending ? "Sending..." : "Send"}
          </button>
        </div>
      </form>

      <p className="agent-chat-footer">
        LOCAL-FIRST · FOUNDER CONTROLLED · CONVERSATION HISTORY SAVED
      </p>
    </section>
  );
}
