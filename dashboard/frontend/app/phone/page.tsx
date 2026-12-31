"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";

const API = process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8000";

type Contact = {
  contact_id: number;
  name: string;
  consent_status: string;
  consent_source: string;
};

type Draft = {
  id: number;
  contact_id: number;
  contact_name: string;
  recipient: string;
  body: string;
  status: string;
  created_at: string;
};

export default function PhonePage() {
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [contactId, setContactId] = useState("");
  const [body, setBody] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function load() {
    const [c, d] = await Promise.all([
      fetch(`${API}/api/communications/consent`, { credentials: "include" }),
      fetch(`${API}/api/communications/drafts`, { credentials: "include" })
    ]);
    if (!c.ok || !d.ok) throw new Error("Communications center could not load.");
    setContacts(await c.json());
    setDrafts(await d.json());
  }

  useEffect(() => {
    load().catch(e => setError(e.message));
  }, []);

  async function updateConsent(id: number, status: string) {
    setError("");
    const response = await fetch(`${API}/api/communications/consent/${id}`, {
      method: "PUT",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ consent_status: status, consent_source: "founder_recorded_in_buddy_hq" })
    });
    if (!response.ok) {
      setError(await response.text());
      return;
    }
    await load();
  }

  async function createDraft(e: FormEvent) {
    e.preventDefault();
    setError("");
    setNotice("");
    const response = await fetch(`${API}/api/communications/drafts`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ contact_id: Number(contactId), body })
    });
    if (!response.ok) {
      setError(await response.text());
      return;
    }
    const result = await response.json();
    setNotice(result.status === "pending_founder_approval"
      ? "Draft saved for your approval. It has NOT been sent."
      : "Draft saved, but recipient consent is not recorded. It cannot be approved or sent.");
    setBody("");
    await load();
  }

  async function decide(id: number, decision: string) {
    const response = await fetch(`${API}/api/communications/drafts/${id}/decision`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision, note: "Founder decision in Buddy HQ" })
    });
    if (!response.ok) {
      setError(await response.text());
      return;
    }
    const result = await response.json();
    setNotice(result.notice || "Decision recorded.");
    await load();
  }

  return (
    <main style={{ minHeight: "100vh", padding: 28, background: "#080d17", color: "#e8eef8" }}>
      <header style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap" }}>
        <div>
          <p style={{ color: "#79baff", letterSpacing: 3 }}>BUDDY HQ / COMMUNICATIONS</p>
          <h1>Phone & Messaging Center</h1>
          <p style={{ color: "#91a1b7" }}>Contact consent, message drafts and founder approval.</p>
        </div>
        <Link href="/" style={{ color: "#79baff" }}>Back to Command Center</Link>
      </header>

      <div style={{ margin: "18px 0", padding: 16, border: "1px solid #8b6a36", borderRadius: 10, background: "#2a2114" }}>
        <strong>Provider not connected — no SMS will be sent.</strong>
        <p style={{ marginBottom: 0 }}>This center records consent and approval only. A phone provider, verified number, secure credentials and delivery testing are still required before sending or receiving texts.</p>
      </div>

      {error && <p role="alert" style={{ color: "#ff9d9d" }}>{error}</p>}
      {notice && <p role="status" style={{ color: "#8fe0b1" }}>{notice}</p>}

      <section style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(300px,1fr))", gap: 18 }}>
        <form onSubmit={createDraft} style={{ background: "#111c2c", padding: 18, borderRadius: 14, border: "1px solid #293c55", display: "grid", gap: 12, alignContent: "start" }}>
          <h2>Prepare a Text Message</h2>
          <select required value={contactId} onChange={e => setContactId(e.target.value)}>
            <option value="">Choose a contact</option>
            {contacts.map(c => <option key={c.contact_id} value={c.contact_id}>{c.name} — consent: {c.consent_status}</option>)}
          </select>
          <textarea required rows={6} maxLength={5000} value={body} onChange={e => setBody(e.target.value)} placeholder="Write a message for founder review..." />
          <button disabled={!contactId || !body.trim()}>Save Message Draft</button>
          <small style={{ color: "#91a1b7" }}>A draft is never sent automatically.</small>
        </form>

        <div style={{ background: "#111c2c", padding: 18, borderRadius: 14, border: "1px solid #293c55" }}>
          <h2>Contact Consent</h2>
          {contacts.length === 0 && <p>No contacts found. Add contacts in the Contact Directory first.</p>}
          {contacts.map(c => (
            <article key={c.contact_id} style={{ padding: "12px 0", borderTop: "1px solid #293c55" }}>
              <strong>{c.name}</strong>
              <p style={{ color: "#91a1b7" }}>Current status: {c.consent_status}</p>
              <div style={{ display: "flex", gap: 7, flexWrap: "wrap" }}>
                <button onClick={() => updateConsent(c.contact_id, "opted_in")}>Record Opt-in</button>
                <button onClick={() => updateConsent(c.contact_id, "opted_out")}>Record STOP / Opt-out</button>
                <button onClick={() => updateConsent(c.contact_id, "unknown")}>Unknown</button>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section style={{ marginTop: 22, background: "#111c2c", padding: 18, borderRadius: 14, border: "1px solid #293c55" }}>
        <h2>Message Approval Queue</h2>
        {drafts.length === 0 && <p style={{ color: "#91a1b7" }}>No message drafts yet.</p>}
        {drafts.map(d => (
          <article key={d.id} style={{ borderTop: "1px solid #293c55", padding: 14 }}>
            <strong>{d.contact_name}</strong> · {d.recipient}
            <p style={{ whiteSpace: "pre-wrap" }}>{d.body}</p>
            <p style={{ color: "#91a1b7" }}>Status: {d.status}</p>
            {d.status === "pending_founder_approval" && (
              <div style={{ display: "flex", gap: 8 }}>
                <button onClick={() => decide(d.id, "approve")}>Approve Draft</button>
                <button onClick={() => decide(d.id, "reject")}>Reject</button>
              </div>
            )}
            {d.status === "awaiting_consent" && (
              <p style={{ color: "#e6bd73" }}>Recipient consent must be recorded before approval.</p>
            )}
            {d.status === "approved_awaiting_provider" && (
              <p style={{ color: "#8fe0b1" }}>Approved. Awaiting provider connection. Not sent.</p>
            )}
          </article>
        ))}
      </section>
    </main>
  );
}
