"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "../lib/api";

const API = process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8000";

type Approval = {
  id: number;
  action_type: string;
  title: string;
  description: string;
  payload: Record<string, unknown>;
  payload_sha256: string;
  payload_integrity_valid: boolean;
  status: "pending" | "approved" | "rejected" | "expired";
  requested_by: string;
  requested_at: string;
  expires_at: string;
  decided_at: string | null;
  decided_by: string | null;
  decision_note: string;
};

type ApprovalEvent = {
  id: number;
  event_type: string;
  actor: string;
  created_at: string;
};

const buttonStyle: React.CSSProperties = {
  background: "#1b293a",
  color: "#dce8f5",
  border: "1px solid #52647a",
  borderRadius: 8,
  padding: "9px 14px",
  cursor: "pointer",
};

function formatDate(value: string | null | undefined) {
  if (!value) return "Not recorded";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export default function ApprovalsPage() {
  const [items, setItems] = useState<Approval[]>([]);
  const [events, setEvents] = useState<Record<number, ApprovalEvent[]>>({});
  const [notes, setNotes] = useState<Record<number, string>>({});
  const [filter, setFilter] = useState("all");
  const [busy, setBusy] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setError("");
    try {
      const response = await apiFetch(`${API}/api/approvals?limit=200`);
      if (!response.ok) {
        throw new Error(response.status === 401
          ? "Founder sign-in is required."
          : `Could not load approvals (${response.status}).`);
      }
      const data = await response.json();
      setItems(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load approvals.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  const loadEvents = async (id: number) => {
    try {
      const response = await apiFetch(`${API}/api/approvals/${id}/events`);
      if (!response.ok) throw new Error(`Audit history unavailable (${response.status}).`);
      const data = await response.json();
      setEvents(current => ({ ...current, [id]: data }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load audit history.");
    }
  };

  const decide = async (id: number, decision: "approved" | "rejected") => {
    setBusy(id);
    setError("");
    try {
      const response = await apiFetch(`${API}/api/approvals/${id}/decision`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ decision, decision_note: notes[id] ?? "" }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail ?? `Decision failed (${response.status}).`);
      await load();
      await loadEvents(id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Decision could not be recorded.");
    } finally {
      setBusy(null);
    }
  };

  const visible = filter === "all" ? items : items.filter(item => item.status === filter);

  return (
    <main style={{ minHeight: "100vh", background: "#0b1018", color: "#e7edf5", padding: 32, fontFamily: "Arial, sans-serif" }}>
      <div style={{ maxWidth: 1050, margin: "0 auto" }}>
        <p style={{ color: "#8ca0b8", letterSpacing: 2, fontSize: 12 }}>AGENT-0001 / FOUNDER CONTROL</p>
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 16 }}>
          <div>
            <h1 style={{ fontSize: 30, margin: "8px 0" }}>Approval Center</h1>
            <p style={{ color: "#aab7c8" }}>Review requests and record founder decisions.</p>
          </div>
          <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
            <button onClick={() => void load()} style={buttonStyle}>Refresh</button>
            <Link href="/" style={{ color: "#a9c8f4" }}>Back to Buddy HQ</Link>
          </div>
        </div>

        <section style={{ border: "1px solid #475569", borderRadius: 10, padding: 16, margin: "22px 0", background: "#151e2b" }}>
          <strong>Approval records a decision only. It does not execute an action.</strong>
          <p style={{ color: "#b7c3d2", marginBottom: 0 }}>
            No purchase, message, call, trade, transfer, application submission, or other
            external action is performed by this page.
          </p>
        </section>

        {error && <p role="alert" style={{ color: "#ffaaaa" }}>{error}</p>}

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 20 }}>
          {["all", "pending", "approved", "rejected", "expired"].map(value => (
            <button key={value} onClick={() => setFilter(value)} style={buttonStyle}>
              {value[0].toUpperCase() + value.slice(1)}
            </button>
          ))}
        </div>

        {loading ? <p>Loading approval requests…</p> :
          visible.length === 0 ? <p style={{ color: "#aab7c8" }}>No requests in this category.</p> :
          <div style={{ display: "grid", gap: 16 }}>
            {visible.map(item => (
              <section key={item.id} style={{ border: "1px solid #344256", borderRadius: 12, padding: 20, background: "#111a26" }}>
                <p style={{ color: "#91a7c0", fontSize: 12 }}>REQUEST #{item.id} · {item.action_type}</p>
                <h2 style={{ fontSize: 19 }}>{item.title}</h2>
                <p style={{ color: "#c0ccda" }}>{item.description || "No additional description."}</p>
                <div style={{ color: "#9eafc2", fontSize: 13, lineHeight: 1.8 }}>
                  <div>Status: {item.status.toUpperCase()}</div>
                  <div>Requested by: {item.requested_by}</div>
                  <div>Requested: {formatDate(item.requested_at)}</div>
                  <div>Expires: {formatDate(item.expires_at)}</div>
                  {item.decided_at && <div>Decision: {item.status} by {item.decided_by} at {formatDate(item.decided_at)}</div>}
                </div>

                <details style={{ marginTop: 14 }}>
                  <summary style={{ cursor: "pointer", color: "#a9c8f4" }}>Review payload and integrity</summary>
                  <p style={{ color: item.payload_integrity_valid ? "#8fdaa9" : "#ffaaaa" }}>
                    Payload integrity: {item.payload_integrity_valid ? "Verified" : "FAILED — do not approve"}
                  </p>
                  <pre style={{ overflowX: "auto", whiteSpace: "pre-wrap", overflowWrap: "anywhere", background: "#080d14", padding: 12, borderRadius: 8, fontSize: 12 }}>
                    {JSON.stringify(item.payload, null, 2)}
                  </pre>
                  <p style={{ color: "#8294a9", fontSize: 11, overflowWrap: "anywhere" }}>SHA-256: {item.payload_sha256}</p>
                </details>

                {item.status === "pending" && item.payload_integrity_valid && (
                  <div style={{ marginTop: 16 }}>
                    <label htmlFor={`note-${item.id}`}>Founder decision note (optional)</label>
                    <textarea
                      id={`note-${item.id}`}
                      value={notes[item.id] ?? ""}
                      maxLength={1000}
                      onChange={event => setNotes(current => ({ ...current, [item.id]: event.target.value }))}
                      rows={2}
                      style={{ width: "100%", boxSizing: "border-box", marginTop: 6, background: "#080d14", color: "#e7edf5", border: "1px solid #39485b", borderRadius: 8, padding: 10 }}
                    />
                    <div style={{ display: "flex", gap: 10, marginTop: 10 }}>
                      <button disabled={busy === item.id} onClick={() => void decide(item.id, "approved")} style={buttonStyle}>
                        {busy === item.id ? "Recording…" : "Approve request"}
                      </button>
                      <button disabled={busy === item.id} onClick={() => void decide(item.id, "rejected")} style={buttonStyle}>
                        Reject request
                      </button>
                    </div>
                  </div>
                )}

                {item.status !== "pending" && <p style={{ color: "#aab7c8" }}>Decision note: {item.decision_note || "None"}</p>}

                <details style={{ marginTop: 14 }} onToggle={event => {
                  if ((event.currentTarget as HTMLDetailsElement).open && !events[item.id]) void loadEvents(item.id);
                }}>
                  <summary style={{ cursor: "pointer", color: "#a9c8f4" }}>Audit history</summary>
                  {!events[item.id] ? <p>Open to load event history.</p> :
                    <ul style={{ color: "#aab7c8", lineHeight: 1.8 }}>
                      {events[item.id].map(event => <li key={event.id}>{formatDate(event.created_at)} — {event.event_type} by {event.actor}</li>)}
                    </ul>}
                </details>
              </section>
            ))}
          </div>
        }
      </div>
    </main>
  );
}
