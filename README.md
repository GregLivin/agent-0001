# Agent-0001

Agent-0001 is a dedicated, Raspberry Pi 5-hosted AI agent project. Its goal is to provide a persistent agent runtime with task management, learning/research workflows, a live operator dashboard, and a 3D CREW WORLD room with a robotic humanoid avatar.

## Project principles

- **One agent only:** this repository is exclusively for Agent-0001.
- **Real activity, not pretend activity:** dashboard and simulation states must come from the agent runtime and its event stream.
- **Human control:** sensitive actions require explicit approval; every action is auditable.
- **Local-first:** memory, tasks, and activity records are stored locally on the Raspberry Pi.
- **Cloud-assisted reasoning is optional:** the Pi can orchestrate tools and storage without needing to run a large language model locally.

## Architecture

| Area | Technology | Responsibility |
|---|---|---|
| Agent runtime | Python | Agent lifecycle, tasks, learning, tools |
| API | FastAPI | Dashboard and runtime interface |
| Local data | SQLite | Tasks, activity, memory metadata |
| Dashboard | Next.js / React | Operator control center |
| 3D simulation | Three.js / React Three Fiber / Drei | CREW WORLD and Agent-0001's room |
| Live updates | WebSockets | Runtime-to-dashboard events |
| Host | Raspberry Pi 5 | Always-on runtime and local persistence |

## Repository layout

```text
agent-0001/
├── agent/
│   ├── api/              # FastAPI application
│   ├── identity/         # Agent profile, mission, operating rules
│   ├── learning/         # Learning pipeline design
│   ├── memory/           # Persistent memory design
│   ├── activity.py       # Activity event records
│   ├── database.py       # SQLite schema and connections
│   ├── tasks.py          # Task storage and status management
│   └── main.py           # Runtime/API entry point
├── dashboard/frontend/   # Next.js operator dashboard
├── simulation/
│   ├── rooms/agent-0001/ # Agent-0001's personal room configuration
│   └── README.md         # CREW WORLD implementation plan
├── knowledge_base/      # Agent-created learning artifacts
├── deployment/raspberry_pi/
├── data/                 # Local SQLite database (not committed)
├── storage/              # Uploads and generated reports (not committed)
└── tests/
```

## Current status

The initial foundation is committed. The Python API stores tasks and activity in SQLite, exposes health/task/activity endpoints, and provides a WebSocket event endpoint. The Next.js dashboard reads the API, displays status/tasks/activity, and can submit tasks.

**Important:** this is the project scaffold, not yet a fully autonomous AI agent. Task creation currently records an assignment; the learning/reasoning worker, actual web research, long-term memory retrieval, and 3D simulation are future milestones. The room preview in the dashboard is a placeholder, not a completed 3D environment.

- [x] Project identity and architecture
- [x] Initial Python API and SQLite task/activity foundation
- [x] Initial Next.js dashboard and task assignment form
- [x] Agent identity and CREW WORLD room configuration
- [ ] Agent reasoning and task execution worker
- [ ] Learning and research pipeline
- [ ] Persistent memory retrieval and knowledge review
- [ ] Interactive 3D room and robotic humanoid
- [ ] First-/third-person navigation
- [ ] Authenticated remote dashboard access
- [ ] Raspberry Pi 5 service deployment and backups

## Backend development

Requires Python 3.11 or newer.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# Raspberry Pi / Linux:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
uvicorn agent.api.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive API documentation is at `http://127.0.0.1:8000/docs`.

## Dashboard development

In a second terminal:

```bash
cd dashboard/frontend
npm install
cp .env.example .env.local
npm run dev
```

Open `http://localhost:3000`. The dashboard expects the backend at `http://127.0.0.1:8000` by default.

## Raspberry Pi 5 deployment

See [deployment/raspberry_pi/README.md](deployment/raspberry_pi/README.md). Keep the API bound to localhost until authenticated remote access is implemented. Do not expose the development API directly to the public internet.

## Safety

Do not commit API keys, passwords, private documents, database files, or personal data. Use `.env` for local secrets. The current scaffold records tasks and activity but does not autonomously execute shell commands, spend money, send external messages, or delete user files.
