"use client";

import {useEffect, useMemo, useState, type FormEvent, useCallback} from "react";
import Link from "next/link";

const API = process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8000";

type EventItem = {
  id: number;
  title: string;
  description: string;
  location: string;
  starts_at: string;
  ends_at: string;
  timezone: string;
  event_type: string;
  reminder_minutes: number;
  status: string;
};

const localInput = (date: Date) => {
  const adjusted = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return adjusted.toISOString().slice(0, 16);
};

export default function CalendarPage() {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [month, setMonth] = useState(new Date());
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [location, setLocation] = useState("");
  const [starts, setStarts] = useState(localInput(new Date()));
  const [ends, setEnds] = useState(localInput(new Date(Date.now() + 3600000)));
  const [kind, setKind] = useState("appointment");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const start = new Date(month.getFullYear(), month.getMonth(), 1).toISOString();
    const end = new Date(month.getFullYear(), month.getMonth() + 1, 1).toISOString();
    const response = await fetch(
      `${API}/api/calendar/events?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`,
      { credentials: "include", cache: "no-store" }
    );
    if (!response.ok) throw new Error("Calendar could not load.");
    setEvents(await response.json());
  }, [month]);

  useEffect(() => {
    load().catch((e) => setError(e instanceof Error ? e.message : "Calendar could not load."));
  }, [load]);

  const days = useMemo(() => {
    const first = new Date(month.getFullYear(), month.getMonth(), 1);
    const offset = first.getDay();
    const count = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
    return [
      ...Array(offset).fill(null),
      ...Array.from({ length: count }, (_, i) => i + 1)
    ];
  }, [month]);

  async function createEvent(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const response = await fetch(`${API}/api/calendar/events`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title, description, location,
          starts_at: new Date(starts).toISOString(),
          ends_at: new Date(ends).toISOString(),
          timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "America/Chicago",
          event_type: kind,
          reminder_minutes: 15
        })
      });
      if (!response.ok) throw new Error(await response.text());
      setTitle("");
      setDescription("");
      setLocation("");
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save event.");
    } finally {
      setBusy(false);
    }
  }

  async function finishEvent(id: number) {
    const response = await fetch(`${API}/api/calendar/events/${id}`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status: "completed" })
    });
    if (!response.ok) {
      setError("Could not update event.");
      return;
    }
    await load();
  }

  async function removeEvent(id: number) {
    if (!confirm("Delete this local calendar event?")) return;
    const response = await fetch(`${API}/api/calendar/events/${id}`, {
      method: "DELETE",
      credentials: "include"
    });
    if (!response.ok) {
      setError("Could not delete event.");
      return;
    }
    await load();
  }

  const byDay = (day: number) => events.filter((event) => {
    const d = new Date(event.starts_at);
    return d.getFullYear() === month.getFullYear() &&
      d.getMonth() === month.getMonth() && d.getDate() === day;
  });

  return (
    <main style={{ minHeight: "100vh", padding: 28, background: "#080d17", color: "#e8eef8" }}>
      <header style={{ display: "flex", justifyContent: "space-between", gap: 16, flexWrap: "wrap" }}>
        <div>
          <p style={{ color: "#79baff", letterSpacing: 3 }}>BUDDY HQ / ORGANIZATION</p>
          <h1>Calendar & Booking Center</h1>
          <p style={{ color: "#91a1b7" }}>Appointments, deadlines, bills, projects and personal events.</p>
        </div>
        <Link href="/" style={{ color: "#79baff" }}>Back to Command Center</Link>
      </header>

      {error && <p role="alert" style={{ color: "#ff9d9d" }}>{error}</p>}

      <section style={{ display: "grid", gridTemplateColumns: "minmax(0, 1.5fr) minmax(280px, 1fr)", gap: 20, marginTop: 24 }}>
        <div style={{ background: "#111c2c", border: "1px solid #293c55", borderRadius: 14, padding: 18 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <button onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))}>← Previous</button>
            <h2>{month.toLocaleDateString(undefined, { month: "long", year: "numeric" })}</h2>
            <button onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))}>Next →</button>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(7,minmax(0,1fr))", gap: 6, marginTop: 18 }}>
            {["Sun","Mon","Tue","Wed","Thu","Fri","Sat"].map(d => <strong key={d} style={{ textAlign: "center", color: "#91a1b7" }}>{d}</strong>)}
            {days.map((day, i) => (
              <div key={i} style={{ minHeight: 92, padding: 6, borderRadius: 8, background: day ? "#17263a" : "transparent", border: day ? "1px solid #293c55" : "none" }}>
                {day && <>
                  <strong>{day}</strong>
                  {byDay(day).map(event => (
                    <div key={event.id} title={event.title} style={{ marginTop: 5, padding: 4, background: event.status === "completed" ? "#174532" : "#17436b", borderRadius: 5, fontSize: 11, overflowWrap: "anywhere" }}>
                      {new Date(event.starts_at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })} {event.title}
                    </div>
                  ))}
                </>}
              </div>
            ))}
          </div>
        </div>

        <form onSubmit={createEvent} style={{ background: "#111c2c", border: "1px solid #293c55", borderRadius: 14, padding: 18, display: "grid", gap: 10, alignContent: "start" }}>
          <h2>Create Event</h2>
          <input required placeholder="Event title" value={title} onChange={e => setTitle(e.target.value)} />
          <select value={kind} onChange={e => setKind(e.target.value)}>
            {["appointment","meeting","deadline","bill","birthday","project","reminder","personal"].map(v => <option key={v}>{v}</option>)}
          </select>
          <label>Start <input required type="datetime-local" value={starts} onChange={e => setStarts(e.target.value)} /></label>
          <label>End <input required type="datetime-local" value={ends} onChange={e => setEnds(e.target.value)} /></label>
          <input placeholder="Location (optional)" value={location} onChange={e => setLocation(e.target.value)} />
          <textarea placeholder="Notes / details" value={description} onChange={e => setDescription(e.target.value)} rows={4} />
          <button disabled={busy}>{busy ? "Saving..." : "Save Calendar Event"}</button>
          <small style={{ color: "#91a1b7" }}>Events are saved locally. External calendar synchronization is not enabled.</small>
        </form>
      </section>

      <section style={{ marginTop: 24, background: "#111c2c", border: "1px solid #293c55", borderRadius: 14, padding: 18 }}>
        <h2>Events This Month</h2>
        {events.length === 0 && <p style={{ color: "#91a1b7" }}>No events recorded for this month.</p>}
        {events.map(event => (
          <article key={event.id} style={{ display: "flex", justifyContent: "space-between", gap: 16, flexWrap: "wrap", padding: 12, borderTop: "1px solid #293c55" }}>
            <div>
              <strong>{event.title}</strong>
              <p style={{ color: "#91a1b7", margin: "5px 0" }}>
                {new Date(event.starts_at).toLocaleString()} · {event.event_type} · {event.location}
              </p>
              <small>{event.description}</small>
            </div>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              {event.status !== "completed" && <button onClick={() => finishEvent(event.id)}>Complete</button>}
              <button onClick={() => removeEvent(event.id)}>Delete</button>
            </div>
          </article>
        ))}
      </section>
    </main>
  );
}
