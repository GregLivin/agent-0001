# Agent-0001

Agent-0001 is a dedicated, Raspberry Pi 5-hosted AI agent project. Its goal is to provide a persistent agent runtime with task management, learning/research workflows, a live operator dashboard, and a 3D CREW WORLD room with a robotic humanoid avatar.

## Project principles

- **One agent only:** this repository is exclusively for Agent-0001.
- **Real activity, not pretend activity:** dashboard and simulation states must come from the agent runtime and its event stream.
- **Human control:** sensitive actions require explicit approval; every action is auditable.
- **Local-first:** memory, tasks, and activity records are stored locally on the Raspberry Pi.
- **Cloud-assisted reasoning is optional:** the Pi can orchestrate tools and storage without needing to run a large language model locally.

## Planned architecture

| Area | Technology | Responsibility |
|---|---|---|
| Agent runtime | Python | Agent lifecycle, tasks, learning, tools |
| API | FastAPI | Dashboard and runtime interface |
| Local data | SQLite | Tasks, activity, memory metadata |
| Dashboard | Next.js / React | Operator control center |
| 3D simulation | Three.js / React Three Fiber / Drei | CREW WORLD and Agent-0001's room |
| Live updates | WebSockets | Real task and activity events |
| Host | Raspberry Pi 5 | Always-on runtime and local persistence |

## Repository layout

```text
agent-0001/
├── agent/
│   ├── core/             # Runtime and lifecycle
│   ├── learning/         # Research and learning workflows
│   ├── memory/           # Persistent memory
│   ├── tasks/            # Task queue and scheduling
│   ├── security/         # Permissions and approvals
│   ├── monitoring/       # Health and activity events
│   └── api/              # FastAPI application
├── dashboard/
│   └── frontend/         # Next.js operator dashboard
├── simulation/
│   ├── world/            # CREW WORLD
│   ├── rooms/agent-0001/ # Agent-0001's personal room
│   ├── avatar/           # Robotic humanoid and animations
│   ├── navigation/       # First- and third-person controls
│   └── synchronization/  # Runtime-to-simulation state
├── knowledge_base/       # Agent-created learning artifacts
├── data/                 # Local SQLite database (not committed)
├── storage/              # Uploads and generated reports (not committed)
├── deployment/raspberry_pi/
└── tests/
```

## Current implementation status

This repository starts with the project foundation. The first milestone is a working local API with persistent task/activity records. The dashboard and simulation will then connect to that real runtime.

- [x] Project identity and architecture
- [ ] Persistent agent runtime and task API
- [ ] Learning and research pipeline
- [ ] Live dashboard
- [ ] Robotic humanoid avatar and 3D room
- [ ] First-/third-person navigation
- [ ] Raspberry Pi 5 service deployment

## Development

The backend targets Python 3.11 or newer.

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

The API will be available at `http://127.0.0.1:8000`; interactive API documentation is at `/docs`.

## Safety

Do not commit API keys, passwords, private documents, database files, or personal data. Use `.env` for local secrets. The initial runtime records tasks and activity but does not autonomously execute shell commands, spend money, send external messages, or delete user files.
