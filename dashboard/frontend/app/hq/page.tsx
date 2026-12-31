"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { apiFetch } from "../lib/api";

const API = process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8000";
type Department = { slug: string; name: string; description: string; enabled: number };
type Achievement = { id: number; title: string; description: string; tier: string; status: string; criteria: string; evidence: unknown[] };
type Portfolio = { portfolio: { id: number; name: string; currency: string; cash_balance: string }; transactions: Array<{ id: number; symbol: string; transaction_type: string; total: string; created_at: string }>; mode: string };
type Report = { id: number; title: string; summary: string; body: string; department_slug: string; evidence_status: string; created_at: string };
type InboxMessage = { id: number; sender: string; recipient: string; subject: string; body: string; read_at: string | null; created_at: string };
type Knowledge = { id: number; title: string; content: string; category: string; verification_status: string; confidence: number };

const tabs = ["Departments", "Knowledge", "Achievements", "Finance", "Research", "Inbox", "Schedules", "System Log"] as const;
type Tab = typeof tabs[number];

async function readJson<T>(path: string): Promise<T> {
  const response = await apiFetch(`${API}${path}`, { cache: "no-store" });
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json() as Promise<T>;
}

export default function BuddyHQPage() {
  const [tab, setTab] = useState<Tab>("Departments");
  const [departments, setDepartments] = useState<Department[]>([]);
  const [achievements, setAchievements] = useState<Achievement[]>([]);
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null);
  const [reports, setReports] = useState<Report[]>([]);
  const [inbox, setInbox] = useState<InboxMessage[]>([]);
  const [knowledge, setKnowledge] = useState<Knowledge[]>([]);
  const [changeLog, setChangeLog] = useState<Array<Record<string, unknown>>>([]);
  const [schedules, setSchedules] = useState<Array<Record<string, unknown>>>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [departmentSlug, setDepartmentSlug] = useState("chief-ai-coordinator");
  const [reportTitle, setReportTitle] = useState("");
  const [reportBody, setReportBody] = useState("");
  const [knowledgeTitle, setKnowledgeTitle] = useState("");
  const [knowledgeContent, setKnowledgeContent] = useState("");
  const [achievementTitle, setAchievementTitle] = useState("");
  const [achievementCriteria, setAchievementCriteria] = useState("");
  const [messageSubject, setMessageSubject] = useState("");
  const [messageBody, setMessageBody] = useState("");
  const [symbol, setSymbol] = useState("DEMO");
  const [quantity, setQuantity] = useState("1");
  const [unitPrice, setUnitPrice] = useState("10");
  const [transactionType, setTransactionType] = useState("buy");

  const refresh = useCallback(async () => {
    setError("");
    try {
      const [d, a, p, r, i, k, c, s] = await Promise.all([
        readJson<Department[]>("/api/departments"),
        readJson<Achievement[]>("/api/achievements"),
        readJson<Portfolio>("/api/finance/portfolio"),
        readJson<Report[]>("/api/research/reports"),
        readJson<InboxMessage[]>("/api/inbox?recipient=founder"),
        readJson<Knowledge[]>("/api/knowledge"),
        readJson<Array<Record<string, unknown>>>("/api/maintenance/change-log"),
        readJson<Array<Record<string, unknown>>>("/api/mission-schedules"),
      ]);
      setDepartments(d); setAchievements(a); setPortfolio(p); setReports(r);
      setInbox(i); setKnowledge(k); setChangeLog(c); setSchedules(s);
      if (d.length && !d.some((item) => item.slug === departmentSlug)) setDepartmentSlug(d[0].slug);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load Buddy HQ data.");
    }
  }, [departmentSlug]);

  useEffect(() => { void refresh(); }, [refresh]);

  async function submit(path: string, payload: unknown, success: string) {
    setBusy(true); setError("");
    try {
      const response = await apiFetch(`${API}${path}`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? `Request failed (${response.status})`);
      }
      await refresh();
      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : success);
      return false;
    } finally { setBusy(false); }
  }

  async function createReport(event: FormEvent) {
    event.preventDefault();
    if (await submit(`/api/departments/${departmentSlug}/reports`, { title: reportTitle, body: reportBody, report_kind: "founder_note", evidence: [] }, "Report saved")) {
      setReportTitle(""); setReportBody("");
    }
  }
  async function createKnowledge(event: FormEvent) {
    event.preventDefault();
    if (await submit("/api/knowledge", { title: knowledgeTitle, content: knowledgeContent, verification_status: "unverified", confidence: 0.5 }, "Knowledge saved")) {
      setKnowledgeTitle(""); setKnowledgeContent("");
    }
  }
  async function createAchievement(event: FormEvent) {
    event.preventDefault();
    if (await submit("/api/achievements", { title: achievementTitle, criteria: achievementCriteria, evidence: [], tier: "bronze" }, "Achievement proposed")) {
      setAchievementTitle(""); setAchievementCriteria("");
    }
  }
  async function createMessage(event: FormEvent) {
    event.preventDefault();
    if (await submit("/api/inbox", { recipient: "founder", subject: messageSubject, body: messageBody, message_type: "internal" }, "Message saved")) {
      setMessageSubject(""); setMessageBody("");
    }
  }
  async function createSimTransaction(event: FormEvent) {
    event.preventDefault();
    await submit("/api/finance/transactions", {
      symbol, transaction_type: transactionType, quantity, unit_price: unitPrice,
      notes: "Founder-entered simulated transaction only",
    }, "Simulation record saved");
  }

  async function decideAchievement(id: number, decision: "verified" | "rejected") {
    setBusy(true); setError("");
    try {
      const response = await apiFetch(`${API}/api/achievements/${id}/decision`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ decision, note: "Founder decision" }),
      });
      if (!response.ok) throw new Error("Achievement decision failed.");
      await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Decision failed."); }
    finally { setBusy(false); }
  }

  async function markRead(id: number) {
    setBusy(true);
    try {
      const response = await apiFetch(`${API}/api/inbox/${id}/read`, { method: "POST" });
      if (!response.ok) throw new Error("Could not mark message read.");
      await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Inbox update failed."); }
    finally { setBusy(false); }
  }

  async function setScheduleApproval(id: number, enabled: boolean) {
    setBusy(true); setError("");
    try {
      const response = await apiFetch(`${API}/api/mission-schedules/${id}/approval`, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? "Schedule approval failed.");
      }
      await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Schedule update failed."); }
    finally { setBusy(false); }
  }

  return (
    <main className="hq-page">
      <header className="hq-header">
        <div><p className="eyebrow">AGENT-0001 · LOCAL OPERATIONS</p><h1>Buddy HQ</h1><p>Departments, knowledge, achievements, simulated finance, reports, and internal messages.</p></div>
        <div className="hq-header-actions"><Link href="/">Command Center</Link><Link href="/gmail">Gmail Inbox</Link><button onClick={() => void refresh()} disabled={busy}>Refresh</button></div>
      </header>
      {error && <div className="hq-error" role="alert">{error}</div>}
      <nav className="hq-tabs" aria-label="Buddy HQ sections">
        {tabs.map((item) => <button key={item} className={tab === item ? "selected" : ""} onClick={() => setTab(item)}>{item}</button>)}
      </nav>

      {tab === "Departments" && <section className="hq-section">
        <h2>Department directory</h2><p className="hq-muted">Departments are organizational workspaces. External research and communications are not enabled by these records.</p>
        <div className="hq-department-grid">{departments.map((d) => <article className="hq-card" key={d.slug}><span className="hq-kicker">{d.slug}</span><h3>{d.name}</h3><p>{d.description}</p><button onClick={() => setDepartmentSlug(d.slug)}>Select for report</button></article>)}</div>
        <form className="hq-form" onSubmit={createReport}><h3>Save department report</h3><label>Department<select value={departmentSlug} onChange={(e) => setDepartmentSlug(e.target.value)}>{departments.map((d) => <option key={d.slug} value={d.slug}>{d.name}</option>)}</select></label><label>Report title<input required value={reportTitle} onChange={(e) => setReportTitle(e.target.value)} /></label><label>Report content<textarea required rows={5} value={reportBody} onChange={(e) => setReportBody(e.target.value)} /></label><button disabled={busy}>Save report</button></form>
      </section>}

      {tab === "Knowledge" && <section className="hq-section"><h2>Knowledge library</h2><p className="hq-muted">Knowledge records retain source and verification status. New entries are unverified until evidence is reviewed.</p><form className="hq-form" onSubmit={createKnowledge}><label>Title<input required value={knowledgeTitle} onChange={(e) => setKnowledgeTitle(e.target.value)} /></label><label>Content<textarea required rows={4} value={knowledgeContent} onChange={(e) => setKnowledgeContent(e.target.value)} /></label><button disabled={busy}>Save knowledge item</button></form><div className="hq-list">{knowledge.map((item) => <article className="hq-card" key={item.id}><div className="hq-row"><h3>{item.title}</h3><span className="hq-status">{item.verification_status}</span></div><p>{item.content}</p><small>{item.category} · confidence {(item.confidence * 100).toFixed(0)}%</small></article>)}</div></section>}

      {tab === "Achievements" && <section className="hq-section"><h2>Achievements & awards</h2><p className="hq-muted">New awards begin as proposed. Founder verification is required before they appear as earned achievements.</p><form className="hq-form" onSubmit={createAchievement}><label>Achievement title<input required value={achievementTitle} onChange={(e) => setAchievementTitle(e.target.value)} /></label><label>Verification criteria<textarea rows={3} value={achievementCriteria} onChange={(e) => setAchievementCriteria(e.target.value)} /></label><button disabled={busy}>Propose achievement</button></form><div className="hq-list">{achievements.map((a) => <article className="hq-card" key={a.id}><div className="hq-row"><h3>{a.title}</h3><span className="hq-status">{a.status} · {a.tier}</span></div><p>{a.description || a.criteria || "No description supplied."}</p>{a.status === "proposed" && <div className="hq-actions"><button disabled={busy} onClick={() => void decideAchievement(a.id, "verified")}>Verify evidence</button><button className="secondary" disabled={busy} onClick={() => void decideAchievement(a.id, "rejected")}>Reject</button></div>}</article>)}</div></section>}

      {tab === "Finance" && <section className="hq-section"><h2>Simulated portfolio</h2><p className="hq-warning">SIMULATION ONLY — no broker connection, real trades, deposits, withdrawals, or financial transactions occur.</p>{portfolio && <div className="hq-card hq-balance"><span>Simulated cash balance</span><strong>{portfolio.portfolio.currency} {portfolio.portfolio.cash_balance}</strong><small>{portfolio.portfolio.name}</small></div>}<form className="hq-form" onSubmit={createSimTransaction}><label>Record type<select value={transactionType} onChange={(e) => setTransactionType(e.target.value)}><option value="buy">Simulated buy</option><option value="sell">Simulated sell</option><option value="deposit">Simulated cash deposit</option><option value="withdraw">Simulated cash withdrawal</option></select></label><label>Symbol<input value={symbol} onChange={(e) => setSymbol(e.target.value)} required /></label><label>Quantity<input type="number" min="0.00000001" step="any" value={quantity} onChange={(e) => setQuantity(e.target.value)} required /></label><label>Unit price<input type="number" min="0" step="any" value={unitPrice} onChange={(e) => setUnitPrice(e.target.value)} required /></label><button disabled={busy}>Save simulation record</button></form><h3>Recent simulated records</h3><div className="hq-list">{portfolio?.transactions.map((t) => <article className="hq-card hq-row" key={t.id}><div><strong>{t.transaction_type.toUpperCase()} · {t.symbol}</strong><small>{new Date(t.created_at).toLocaleString()}</small></div><strong>{t.total}</strong></article>)}</div></section>}

      {tab === "Research" && <section className="hq-section"><h2>Research reports</h2><p className="hq-warning">Local-only mode: this screen stores reports but does not browse the internet or retrieve current listings, jobs, odds, or market prices.</p><div className="hq-list">{reports.map((r) => <article className="hq-card" key={r.id}><div className="hq-row"><h3>{r.title}</h3><span className="hq-status">{r.evidence_status}</span></div><p>{r.summary}</p><details><summary>Open report</summary><pre>{r.body}</pre></details><small>{r.department_slug} · {new Date(r.created_at).toLocaleString()}</small></article>)}</div></section>}

      {tab === "Inbox" && <section className="hq-section"><h2>Founder inbox</h2><form className="hq-form" onSubmit={createMessage}><label>Subject<input required value={messageSubject} onChange={(e) => setMessageSubject(e.target.value)} /></label><label>Message<textarea required rows={4} value={messageBody} onChange={(e) => setMessageBody(e.target.value)} /></label><button disabled={busy}>Save internal message</button></form><div className="hq-list">{inbox.map((m) => <article className="hq-card" key={m.id}><div className="hq-row"><h3>{m.subject}</h3><span className="hq-status">{m.read_at ? "read" : "unread"}</span></div><p>{m.body}</p><small>{m.sender} · {new Date(m.created_at).toLocaleString()}</small>{!m.read_at && <button onClick={() => void markRead(m.id)} disabled={busy}>Mark read</button>}</article>)}</div></section>}

      {tab === "Schedules" && <section className="hq-section"><h2>Recurring mission definitions</h2><p className="hq-warning">Schedules are stored as disabled proposals. They do not run until the scheduling engine, founder approval, and runtime verification are implemented.</p><div className="hq-list">{schedules.map((s, index) => <article className="hq-card" key={String(s.id ?? index)}><h3>{String(s.name)}</h3><p>{String(s.mission_title)} · {String(s.timezone)}</p><span className="hq-status">{Boolean(s.enabled) && Boolean(s.founder_approved) ? "approved · enabled" : "disabled · awaiting approval"}</span><p><small>Schedule: {JSON.stringify(s.schedule)}</small></p><button disabled={busy} onClick={() => void setScheduleApproval(Number(s.id), !(Boolean(s.enabled) && Boolean(s.founder_approved)))}>{s.enabled && s.founder_approved ? "Disable schedule" : "Approve & enable schedule"}</button></article>)}</div><p className="hq-muted">Required schedules include weekday 6:00 AM Houston property reports, daily job-search preparation, daily market research for a simulated portfolio, daily business and AI/robotics innovation work, and sports intelligence reporting.</p></section>}

      {tab === "System Log" && <section className="hq-section"><h2>System change log</h2><p className="hq-muted">A persistent record of recorded system changes. This is not a substitute for operating-system or security telemetry.</p><div className="hq-list">{changeLog.map((entry, index) => <article className="hq-card" key={String(entry.id ?? index)}><div className="hq-row"><strong>{String(entry.change_type ?? "Change")}</strong><span className="hq-status">{String(entry.actor ?? "unknown")}</span></div><p>{String(entry.description ?? "")}</p><small>{String(entry.created_at ?? "")}</small></article>)}</div></section>}
    </main>
  );
}
