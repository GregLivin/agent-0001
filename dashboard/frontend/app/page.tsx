
"use client";

import dynamic from "next/dynamic";
import { useEffect, useState, type FormEvent } from "react";
import {
  Activity, Bot, BookOpen, Brain, CircleDot,
  ClipboardList, Wifi, Home
} from "lucide-react";
import ContactDirectory from "./components/ContactDirectory";
import OrderForFriend from "./components/orders/OrderForFriend";
import AgentChat from "./components/chat/AgentChat";

const ResidenceScene = dynamic(
  () => import("./components/residence/ResidenceScene"),
  { ssr: false }
);

type Task = {
  id: number;
  title: string;
  description: string;
  status: string;
  priority: string;
  created_at: string;
};

type ActivityEvent = {
  id: number;
  event_type: string;
  message: string;
  created_at: string;
};

const API =
  process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://127.0.0.1:8000";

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

      if (!health.ok || !taskResponse.ok || !activityResponse.ok) {
        throw new Error("API unavailable");
      }

      setOnline(true);
      setTasks(await taskResponse.json());
      setEvents(await activityResponse.json());
      setError("");
    } catch {
      setOnline(false);
      setError(
        "Cannot reach Agent-0001. Check that the local Python API is running."
      );
    }
  }

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => void refresh(), 5000);
    return () => window.clearInterval(timer);
  }, []);

  async function addTask(event: FormEvent<HTMLFormElement>) {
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

  const activeCount = tasks.filter(
    (task) => task.status === "in_progress"
  ).length;

  const completedCount = tasks.filter(
    (task) => task.status === "completed"
  ).length;

  return (
    <main className="dual-shell">
      <aside className="control-column">
        <header className="dual-topbar">
          <div className="brand">
            <div className="brand-mark"><Bot size={22} /></div>
            <div>
              <strong>AGENT-0001</strong>
              <span>FOUNDER CONTROL CENTER</span>
            </div>
          </div>

          <div className="connection">
            <span className={online ? "dot online" : "dot"} />
            {online ? "ONLINE" : "OFFLINE"}
          </div>
        </header>

        <section className="dual-hero">
          <p className="eyebrow">PERSONAL AI OPERATOR</p>
          <h1>Good to see you.</h1>
          <p className="muted small">
            Agent-0001 command and control.
          </p>
        </section>

        {error && <div className="notice">{error}</div>}

        <section className="dual-stats">
          <article className="stat">
            <Activity />
            <strong>{activeCount}</strong>
            <span>Active tasks</span>
          </article>
          <article className="stat">
            <ClipboardList />
            <strong>{tasks.length}</strong>
            <span>Total tasks</span>
          </article>
          <article className="stat">
            <CircleDot />
            <strong>{completedCount}</strong>
            <span>Completed</span>
          </article>
          <article className="stat">
            <Wifi />
            <strong>{online ? "Online" : "Offline"}</strong>
            <span>Runtime</span>
          </article>
        </section>

        <article className="panel dual-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">TASK CONTROL</p>
              <h2>Assign a task</h2>
            </div>
            <ClipboardList />
          </div>

          <form className="task-form" onSubmit={addTask}>
            <input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Give Agent-0001 a task..."
              aria-label="New task title"
            />
            <button type="submit" disabled={!online || !title.trim()}>
              Assign
            </button>
          </form>

          <div className="task-list">
            {tasks.slice(0, 6).map((task) => (
              <div className="task-row" key={task.id}>
                <span className={`task-state ${task.status}`} />
                <div>
                  <strong>{task.title}</strong>
                  <span>
                    {task.status.replace("_", " ")} · {task.priority}
                  </span>
                </div>
              </div>
            ))}

            {tasks.length === 0 && (
              <p className="muted small">No tasks assigned yet.</p>
            )}
          </div>
        </article>

        <article className="panel dual-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">LIVE OBSERVATION</p>
              <h2>Recent activity</h2>
            </div>
            <Activity />
          </div>

          <div className="event-list">
            {events.slice(0, 8).map((item) => (
              <div className="event-row" key={item.id}>
                <span className="event-icon"><Activity size={15} /></span>
                <div>
                  <strong>{item.message}</strong>
                  <span>
                    {item.event_type} ·{" "}
                    {new Date(item.created_at + "Z").toLocaleString()}
                  </span>
                </div>
              </div>
            ))}

            {events.length === 0 && (
              <p className="muted small">
                Agent activity will appear here.
              </p>
            )}
          </div>
        </article>

        <article className="panel dual-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">KNOWLEDGE & MEMORY</p>
              <h2>Learning workspace</h2>
            </div>
            <Brain />
          </div>

          <div className="learning-links">
            <div>
              <BookOpen />
              <span>
                <strong>Research library</strong>
                <small>Sources, notes, and reports</small>
              </span>
            </div>
            <div>
              <Brain />
              <span>
                <strong>Persistent memory</strong>
                <small>Stored facts and agent context</small>
              </span>
            </div>
          </div>
          <p className="muted small">
            Memory and knowledge controls will connect to the stored
            knowledge system in a later milestone.
          </p>
        </article>

        <AgentChat />

        <OrderForFriend />

        <ContactDirectory />

        <footer>LOCAL-FIRST · FOUNDER CONTROLLED · AGENT-0001</footer>
      </aside>

      <section className="residence-column">
        <header className="residence-toolbar">
          <div>
            <p className="eyebrow">CREW WORLD · LIVE ENVIRONMENT</p>
            <h2><Home size={19} /> Agent-0001 Residence</h2>
            <p>Private beachfront penthouse</p>
          </div>
          <span className="tag">INTERACTIVE WORLD</span>
        </header>

        <div className="residence-stage">
          <ResidenceScene />
        </div>
      </section>
    </main>
  );
}
