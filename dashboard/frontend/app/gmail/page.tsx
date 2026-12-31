"use client";
import Link from "next/link";

import { useCallback, useEffect, useState } from "react";
import { apiFetch } from "../lib/api";

const API = process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8000";
type Status = { connected: boolean; connected_email: string; connected_at: string | null; last_test_at: string | null; last_test_status: string; delivery_enabled: boolean; delivery_supported: boolean; delivery_note: string };
type Message = { id: string; thread_id: string; sender: string; recipient: string; subject: string; date: string; snippet: string; unread: boolean; starred: boolean };
type MessageDetail = { id: string; thread_id: string; sender: string; recipient: string; subject: string; date: string; body: string; labels: string[] };

async function jsonRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await apiFetch(`${API}${path}`, { cache: "no-store", ...init });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail ?? `Request failed (${response.status})`);
  return data as T;
}

export default function GmailPage() {
  const [status, setStatus] = useState<Status | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [selected, setSelected] = useState<MessageDetail | null>(null);
  const [query, setQuery] = useState("in:inbox");
  const [search, setSearch] = useState("in:inbox");
  const [subject, setSubject] = useState("Buddy Gmail connection test");
  const [body, setBody] = useState("This is a founder-triggered test message from Buddy HQ. No recurring briefing has been enabled.");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const refreshStatus = useCallback(async () => {
    const result = await jsonRequest<Status>("/api/integrations/gmail/status");
    setStatus(result);
  }, []);

  const loadMessages = useCallback(async (q = search) => {
    const result = await jsonRequest<{ messages: Message[] }>("/api/integrations/gmail/messages?q=" + encodeURIComponent(q));
    setMessages(result.messages);
  }, [search]);

  const refresh = useCallback(async () => {
    setError("");
    try {
      await refreshStatus();
      const current = await jsonRequest<Status>("/api/integrations/gmail/status");
      if (current.connected) await loadMessages();
      else setMessages([]);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not load Gmail."); }
  }, [loadMessages, refreshStatus]);

  useEffect(() => { void refresh(); }, [refresh]);

  async function connect() {
    setBusy(true); setError("");
    try {
      const result = await jsonRequest<{ authorization_url: string }>("/api/integrations/gmail/connect", { method: "POST" });
      window.location.assign(result.authorization_url);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not start Google authorization."); setBusy(false); }
  }

  async function openMessage(id: string) {
    setBusy(true); setError("");
    try {
      const detail = await jsonRequest<MessageDetail>(`/api/integrations/gmail/messages/${encodeURIComponent(id)}`);
      setSelected(detail);
      await action(id, "mark_read", false);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not open message."); }
    finally { setBusy(false); }
  }

  async function action(id: string, value: string, reload = true) {
    await jsonRequest(`/api/integrations/gmail/messages/${encodeURIComponent(id)}/action`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: value }),
    });
    if (reload) await loadMessages();
    if (selected?.id === id && value === "mark_read") {
      setSelected((current) => current ? { ...current, labels: current.labels.filter((label) => label !== "UNREAD") } : current);
    }
  }

  async function sendTest() {
    setBusy(true); setError("");
    try {
      await jsonRequest("/api/integrations/gmail/send-founder-test", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ subject, body }),
      });
      await refreshStatus();
    } catch (err) { setError(err instanceof Error ? err.message : "Test email failed."); }
    finally { setBusy(false); }
  }

  async function disconnect() {
    if (!window.confirm("Disconnect Gmail from Buddy HQ?")) return;
    setBusy(true); setError("");
    try {
      await jsonRequest("/api/integrations/gmail/disconnect", { method: "POST" });
      setSelected(null); await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Could not disconnect Gmail."); }
    finally { setBusy(false); }
  }

  return (
    <main className="hq-page">
      <header className="hq-header">
        <div><p className="eyebrow">AGENT-0001 · FOUNDER MESSAGING</p><h1>Gmail</h1><p>Read your inbox inside Buddy HQ. Message actions are limited to read status, stars, and archive.</p></div>
        <div className="hq-header-actions"><Link href="/hq">Buddy HQ</Link><Link href="/">Command Center</Link><button onClick={() => void refresh()} disabled={busy}>Refresh</button></div>
      </header>
      {error && <div className="hq-error" role="alert">{error}</div>}
      {!status?.connected ? (
        <section className="hq-section">
          <h2>Connect your Gmail account</h2>
          <p className="hq-warning">Google authorization will grant Gmail message access and label changes. Buddy will not expose delete, trash, forwarding, or automatic reply controls. Automatic briefing delivery stays disabled until separately tested and enabled.</p>
          <button onClick={() => void connect()} disabled={busy}>Connect Google account</button>
        </section>
      ) : (
        <>
          <section className="hq-section">
            <div className="hq-row"><div><h2>Connected account</h2><p>{status.connected_email}</p><small>Connected {status.connected_at ? new Date(status.connected_at).toLocaleString() : "—"}</small></div><button className="secondary" onClick={() => void disconnect()} disabled={busy}>Disconnect</button></div>
            <p className="hq-warning">Daily briefing delivery: {status.delivery_enabled ? "enabled" : "disabled"}. {status.delivery_note}</p>
          </section>
          <section className="hq-section">
            <h2>Send a connection test</h2>
            <p className="hq-muted">This manual test can only be sent to the connected, configured founder address. It does not enable scheduled delivery.</p>
            <div className="hq-form"><label>Subject<input value={subject} onChange={(e) => setSubject(e.target.value)} /></label><label>Message<textarea rows={3} value={body} onChange={(e) => setBody(e.target.value)} /></label><button onClick={() => void sendTest()} disabled={busy}>Send test to my email</button></div>
            <small>Last test: {status.last_test_at ? new Date(status.last_test_at).toLocaleString() : "Not tested"} · {status.last_test_status}</small>
          </section>
          <section className="hq-section">
            <h2>Inbox</h2>
            <form className="hq-form" onSubmit={(event) => { event.preventDefault(); setSearch(query); void loadMessages(query); }}>
              <label>Search Gmail<input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="in:inbox is:unread from:..." /></label>
              <button disabled={busy}>Search</button>
            </form>
            <div className="hq-list">
              {messages.map((message) => <article className="hq-card" key={message.id}>
                <div className="hq-row"><h3>{message.subject || "(no subject)"}</h3><span className="hq-status">{message.unread ? "Unread" : "Read"}{message.starred ? " · Starred" : ""}</span></div>
                <p><strong>From:</strong> {message.sender}</p><p>{message.snippet}</p><small>{message.date}</small>
                <div className="hq-actions">
                  <button onClick={() => void openMessage(message.id)} disabled={busy}>Open</button>
                  <button className="secondary" onClick={() => void action(message.id, message.unread ? "mark_read" : "mark_unread")} disabled={busy}>{message.unread ? "Mark read" : "Mark unread"}</button>
                  <button className="secondary" onClick={() => void action(message.id, message.starred ? "unstar" : "star")} disabled={busy}>{message.starred ? "Unstar" : "Star"}</button>
                  <button className="secondary" onClick={() => void action(message.id, "archive")} disabled={busy}>Archive</button>
                </div>
              </article>)}
              {!messages.length && <p className="hq-muted">No messages found for this search.</p>}
            </div>
          </section>
          {selected && <section className="hq-section">
            <div className="hq-row"><h2>{selected.subject}</h2><button className="secondary" onClick={() => setSelected(null)}>Close message</button></div>
            <p><strong>From:</strong> {selected.sender}</p><p><strong>To:</strong> {selected.recipient}</p><p>{selected.date}</p>
            <pre className="hq-message-body">{selected.body}</pre>
            <p className="hq-warning">Reply sending and deletion are not available in this release.</p>
          </section>}
        </>
      )}
    </main>
  );
}
