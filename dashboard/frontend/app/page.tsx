"use client";

import { useEffect, useState } from "react";
import { Activity, Bot, BookOpen, Brain, CircleDot, ClipboardList, Wifi } from "lucide-react";

type Task = { id: number; title: string; description: string; status: string; priority: string; created_at: string };
type ActivityEvent = { id: number; event_type: string; message: string; created_at: string };

const API = process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://127.0.0.1:8000";

export default function DashboardPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [events, setEvents] = useState<ActivityEvent[]>([]);
  const [online, setOnline] = useState(false);
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");

  async function refresh() {
    try {
      const [health, taskResponse, activityResponse] = await Promise.all([
        fetch(`${API}/health`),
        fetch(`${API}/api/tasks`),
        fetch(`${API}/api/activity?limit=12`),
      ]);
      if (!health.ok || !taskResponse.ok || !activityResponse.ok) throw new Error("API unavailable");
      setOnline(true);
      setTasks(await taskResponse.json());
      setEvents(await activityResponse.json());
      setError("");
    } catch {
      setOnline(false);
      setError("Cannot reach Agent-0001. Start the Python API and check the API address.");
    }
  }

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => void refresh(), 5000);
    return () => window.clearInterval(timer);
  }, []);

  async function addTask(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!title.trim()) return;
    try {
      const response = await fetch(`${API}/api/tasks`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: title.trim() }),
      });
      if (!response.ok) throw new Error("Task could not be saved");
      setTitle("");
      await refresh();
    } catch {
      setError("Task could not be saved. Check the API connection.");
    }
  }

  const activeCount = tasks.filter((task) => task.status === "in_progress").length;
  const completedCount = tasks.filter((task) => task.status === "completed").length;

  return (
    <main className="shell">
      <header className="topbar">
        <div className="brand"><div className="brand-mark"><Bot size={22} /></div><div><strong>MY CREW</strong><span>AGENT CONTROL CENTER</span></div></div>
        <div className="connection"><span className={online ? "dot online" : "dot"} />{online ? "AGENT ONLINE" : "DISCONNECTED"}</div>
      </header>

      <section className="hero">
        <div>
          <p className="eyebrow">PERSONAL AGENT / 0001</p>
          <h1>Agent-0001</h1>
          <p className="muted">Independent AI agent · Raspberry Pi 5 runtime</p>
        </div>
        <div className="avatar"><Bot size={58} strokeWidth={1.2} /><span>ROBOTIC HUMANOID</span></div>
      </section>

      {error && <div className="notice">{error}</div>}

      <section className="stats">
        <article className="stat"><Activity /><strong>{activeCount}</strong><span>Active tasks</span></article>
        <article className="stat"><ClipboardList /><strong>{tasks.length}</strong><span>Total tasks</span></article>
        <article className="stat"><CircleDot /><strong>{completedCount}</strong><span>Completed</span></article>
        <article className="stat"><Wifi /><strong>{online ? "Online" : "Offline"}</strong><span>Runtime status</span></article>
      </section>

      <section className="grid">
        <article className="panel simulation">
          <div className="panel-heading"><div><p className="eyebrow">CREW WORLD</p><h2>Agent-0001's Room</h2></div><span className="tag">SIMULATION FOUNDATION</span></div>
          <div className="room-preview">
            <div className="room-grid" />
            <div className="robot"><Bot size={76} strokeWidth={1} /></div>
            <div className="desk"><span>AGENT WORKSTATION</span><div className="screen" /></div>
            <div className="room-caption"><span className="live-pulse" /> 3D ROOM MODULE NEXT · FIRST / THIRD PERSON</div>
          </div>
          <p className="muted small">This is the dashboard placeholder. The interactive 3D room, robotic model, and camera controls are the next simulation milestone.</p>
        </article>

        <article className="panel">
          <div className="panel-heading"><div><p className="eyebrow">TASK CONTROL</p><h2>Assign a task</h2></div><ClipboardList /></div>
          <form className="task-form" onSubmit={addTask}>
            <input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Example: Research AI agent memory systems" aria-label="New task title" />
            <button type="submit" disabled={!online || !title.trim()}>Assign task</button>
          </form>
          <div className="task-list">
            {tasks.slice(0, 6).map((task) => <div className="task-row" key={task.id}><span className={`task-state ${task.status}`} /><div><strong>{task.title}</strong><span>{task.status.replace("_", " ")} · {task.priority}</span></div></div>)}
            {tasks.length === 0 && <p className="muted small">No tasks yet. Assign the first task above.</p>}
          </div>
        </article>

        <article className="panel">
          <div className="panel-heading"><div><p className="eyebrow">LIVE OBSERVATION</p><h2>Recent activity</h2></div><Activity /></div>
          <div className="event-list">
            {events.slice(0, 8).map((item) => <div className="event-row" key={item.id}><span className="event-icon"><Activity size={15} /></span><div><strong>{item.message}</strong><span>{item.event_type} · {new Date(item.created_at + "Z").toLocaleString()}</span></div></div>)}
            {events.length === 0 && <p className="muted small">Agent activity will appear here as the runtime records events.</p>}
          </div>
        </article>

        <article className="panel learning">
          <div className="panel-heading"><div><p className="eyebrow">KNOWLEDGE & MEMORY</p><h2>Learning workspace</h2></div><Brain /></div>
          <div className="learning-links"><div><BookOpen /><span><strong>Research library</strong><small>Sources, notes, and reports</small></span></div><div><Brain /><span><strong>Persistent memory</strong><small>Reviewed facts and agent context</small></span></div></div>
          <p className="muted small">Learning and memory interfaces will connect to the agent's stored knowledge in a later milestone.</p>
        </article>
      </section>
      <footer>AGENT-0001 · LOCAL-FIRST · HUMAN-APPROVED ACTIONS</footer>
    </main>
  );
}
