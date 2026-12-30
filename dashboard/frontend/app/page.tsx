"use client";

import dynamic from "next/dynamic";
import { useEffect, useState, type FormEvent } from "react";
import {
  Activity,
  Bot,
  Brain,
  CheckCircle2,
  CircleDot,
  ClipboardList,
  Clock3,
  Home,
  MessageSquare,
  ShieldCheck,
  Wifi,
  Zap,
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

type Health = {
  status?: string;
  agent_id?: string;
  agent_name?: string;
  model_configured?: boolean;
  runtime_version?: string;
};

const API =
  process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://127.0.0.1:8000";

export default function DashboardPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [events, setEvents] = useState<ActivityEvent[]>([]);
  const [health, setHealth] = useState<Health | null>(null);
  const [online, setOnline] = useState(false);
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState("");

  async function refresh() {
    try {
      const [healthResponse, taskResponse, activityResponse] =
        await Promise.all([
          fetch(`${API}/health`, { cache: "no-store" }),
          fetch(`${API}/api/tasks`, { cache: "no-store" }),
          fetch(`${API}/api/activity?limit=12`, { cache: "no-store" }),
        ]);

      if (
        !healthResponse.ok ||
        !taskResponse.ok ||
        !activityResponse.ok
      ) {
        throw new Error("One or more Agent-0001 services are unavailable.");
      }

      const [healthData, taskData, activityData] = await Promise.all([
        healthResponse.json(),
        taskResponse.json(),
        activityResponse.json(),
      ]);

      setHealth(healthData);
      setTasks(Array.isArray(taskData) ? taskData : []);
      setEvents(Array.isArray(activityData) ? activityData : []);
      setOnline(true);
      setError("");
      setLastUpdated(new Date().toLocaleTimeString());
    } catch {
      setOnline(false);
      setError(
        "Cannot reach the Agent-0001 API. Check the local Python backend."
      );
    }
  }

  useEffect(() => {
    void refresh();

    const timer = window.setInterval(() => {
      void refresh();
    }, 5000);

    return () => window.clearInterval(timer);
  }, []);

  async function addTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const cleanTitle = title.trim();
    if (!cleanTitle || !online) return;

    try {
      const response = await fetch(`${API}/api/tasks`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: cleanTitle }),
      });

      if (!response.ok) {
        throw new Error("Task could not be saved.");
      }

      setTitle("");
      await refresh();
    } catch {
      setError("The task could not be saved.");
    }
  }

  const activeCount = tasks.filter(
    (task) => task.status === "in_progress"
  ).length;

  const completedCount = tasks.filter(
    (task) => task.status === "completed"
  ).length;

  const pendingCount = tasks.filter(
    (task) => task.status === "pending"
  ).length;

  return (
    <main className="command-shell">

      {/* GLOBAL HEADER */}

      <header className="command-header">
        <div className="command-brand">
          <div className="command-brand-icon">
            <Bot size={25} />
          </div>

          <div>
            <strong>AGENT-0001</strong>
            <span>INDEPENDENT AI PARTNER</span>
          </div>
        </div>

        <nav className="command-nav">
          <a className="active" href="#overview">
            <Activity size={15} /> Overview
          </a>
          <a href="#residence">
            <Home size={15} /> Residence
          </a>
          <a href="#tasks">
            <ClipboardList size={15} /> Tasks
          </a>
          <a href="#messenger">
            <MessageSquare size={15} /> Messenger
          </a>
          <a href="#security">
            <ShieldCheck size={15} /> Security
          </a>
        </nav>

        <div className="command-connection">
          <span className={online ? "connection-light online" : "connection-light"} />
          <span>{online ? "SYSTEM ONLINE" : "SYSTEM OFFLINE"}</span>
        </div>
      </header>

      {error && (
        <div className="command-alert">
          <CircleDot size={16} />
          {error}
        </div>
      )}

      {/* THREE-PANEL COMMAND CENTER */}

      <div className="command-grid" id="overview">

        {/* LEFT SYSTEM PANEL */}

        <aside className="system-panel">

          <section className="system-identity">
            <p className="eyebrow">FOUNDER CONTROL</p>
            <h1>Command Center</h1>
            <p>Agent-0001 operational overview.</p>

            <div className="system-status">
              <span className={online ? "status-light online" : "status-light"} />
              <span>{online ? "Connected to local runtime" : "Awaiting backend connection"}</span>
            </div>
          </section>

          <section className="system-card">
            <div className="system-card-heading">
              <span>ACCOUNT OVERVIEW</span>
              <Brain size={17} />
            </div>

            <div className="financial-primary">
              <span>Account balance</span>
              <strong>Not connected</strong>
              <small>Awaiting verified financial data</small>
            </div>

            <div className="financial-grid">
              <div>
                <span>Profit / Loss</span>
                <strong>—</strong>
              </div>
              <div>
                <span>Daily rate</span>
                <strong>—</strong>
              </div>
              <div>
                <span>Creation date</span>
                <strong>—</strong>
              </div>
              <div>
                <span>Days running</span>
                <strong>—</strong>
              </div>
            </div>

            <p className="system-footnote">
              Financial values are not fabricated or estimated.
            </p>
          </section>

          <section className="system-card">
            <div className="system-card-heading">
              <span>LIVE OPERATIONS</span>
              <Activity size={17} />
            </div>

            <div className="operation-row">
              <span><Zap size={15} /> Active tasks</span>
              <strong>{activeCount}</strong>
            </div>

            <div className="operation-row">
              <span><ClipboardList size={15} /> Pending tasks</span>
              <strong>{pendingCount}</strong>
            </div>

            <div className="operation-row">
              <span><CheckCircle2 size={15} /> Completed tasks</span>
              <strong>{completedCount}</strong>
            </div>

            <div className="operation-row">
              <span><Wifi size={15} /> Model configured</span>
              <strong>{health?.model_configured ? "YES" : "—"}</strong>
            </div>

            <div className="operation-row">
              <span><Bot size={15} /> Runtime version</span>
              <strong>{health?.runtime_version ?? "—"}</strong>
            </div>
          </section>

          <section className="system-card" id="tasks">
            <div className="system-card-heading">
              <span>TASK MANAGEMENT</span>
              <ClipboardList size={17} />
            </div>

            <form className="command-task-form" onSubmit={addTask}>
              <input
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Assign Agent-0001 a task..."
                aria-label="New task title"
              />
              <button type="submit" disabled={!online || !title.trim()}>
                Assign
              </button>
            </form>

            <div className="command-task-list">
              {tasks.slice(0, 7).map((task) => (
                <div className="command-task" key={task.id}>
                  <span className={`task-indicator ${task.status}`} />
                  <div>
                    <strong>{task.title}</strong>
                    <small>
                      {task.status.replaceAll("_", " ")} · {task.priority}
                    </small>
                  </div>
                </div>
              ))}

              {tasks.length === 0 && (
                <p className="system-empty">No tasks available.</p>
              )}
            </div>
          </section>

          <section className="system-card" id="security">
            <div className="system-card-heading">
              <span>FOUNDER SAFEGUARDS</span>
              <ShieldCheck size={17} />
            </div>

            <div className="security-line">
              <ShieldCheck size={16} />
              Founder approval required for sensitive actions
            </div>
            <div className="security-line">
              <ShieldCheck size={16} />
              Financial permissions must remain restricted
            </div>
            <div className="security-line">
              <ShieldCheck size={16} />
              External communications require authorization
            </div>
          </section>

          <section className="system-card">
            <div className="system-card-heading">
              <span>RECENT ACTIVITY</span>
              <Clock3 size={17} />
            </div>

            <div className="command-events">
              {events.slice(0, 6).map((item) => (
                <div className="command-event" key={item.id}>
                  <span className="event-indicator" />
                  <div>
                    <strong>{item.message}</strong>
                    <small>{item.event_type}</small>
                  </div>
                </div>
              ))}

              {events.length === 0 && (
                <p className="system-empty">Activity will appear here.</p>
              )}
            </div>
          </section>

          <section className="system-card system-extra">
            <div className="system-card-heading">
              <span>CONTACTS & SERVICES</span>
              <CircleDot size={17} />
            </div>
            <ContactDirectory />
          </section>

          <section className="system-card system-extra">
            <div className="system-card-heading">
              <span>ORDER FOR FRIEND</span>
              <ClipboardList size={17} />
            </div>
            <OrderForFriend />
          </section>

          <footer className="system-footer">
            LOCAL-FIRST · FOUNDER CONTROLLED
            <br />
            Last refresh: {lastUpdated || "Waiting for connection"}
          </footer>
        </aside>

        {/* CENTRAL 3D RESIDENCE */}

        <section className="world-panel" id="residence">

          <div className="world-heading">
            <div>
              <p className="eyebrow">AGENT-0001 · PRIVATE ENVIRONMENT</p>
              <h2><Home size={22} /> Residence</h2>
              <p>Luxury beachfront penthouse · Interactive 3D environment</p>
            </div>

            <div className="world-live">
              <span className="connection-light online" />
              LIVE WORLD
            </div>
          </div>

          <div className="world-stage">
            <ResidenceScene />
          </div>

          <div className="world-bottom">
            <div>
              <strong>AGENT-0001 RESIDENCE</strong>
              <span>Two floors · Garage · Oceanfront terrace</span>
            </div>
            <div className="world-controls">
              <span>WASD · MOVE</span>
              <span>SHIFT · RUN</span>
              <span>MOUSE · LOOK</span>
            </div>
          </div>

          <div className="world-info-grid">
            <div>
              <Home size={17} />
              <span>
                <strong>Residence</strong>
                <small>Private environment</small>
              </span>
            </div>
            <div>
              <Bot size={17} />
              <span>
                <strong>Agent identity</strong>
                <small>{health?.agent_name ?? "Agent-0001"}</small>
              </span>
            </div>
            <div>
              <Wifi size={17} />
              <span>
                <strong>Runtime</strong>
                <small>{online ? "Connected" : "Disconnected"}</small>
              </span>
            </div>
          </div>

        </section>

        {/* RIGHT MESSENGER PANEL */}

        <aside className="messenger-panel" id="messenger">
          <div className="messenger-heading">
            <div className="messenger-avatar">
              <Bot size={24} />
            </div>

            <div>
              <p className="eyebrow">DIRECT COMMUNICATION</p>
              <h2>Agent-0001</h2>
              <span>
                <span className={online ? "connection-light online" : "connection-light"} />
                {online ? "Local agent connected" : "Backend unavailable"}
              </span>
            </div>
          </div>

          <div className="messenger-subheading">
            <MessageSquare size={16} />
            FOUNDER MESSENGER
          </div>

          <div className="messenger-chat">
            <AgentChat />
          </div>

          <div className="messenger-footer">
            <ShieldCheck size={14} />
            PRIVATE LOCAL COMMUNICATION
          </div>
        </aside>

      </div>
    </main>
  );
}
