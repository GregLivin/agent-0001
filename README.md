# Buddy - Agent-0001
**An independent, local-first AI companion and engineering partner.**

Buddy (AGENT-0001) is a standalone AI project created by Greg. It is developed independently of the MY CREW project.

The goal is to build a persistent AI partner that can reason, communicate, manage assigned work, learn from approved information, support engineering and business projects, and gradually gain additional capabilities through carefully governed tools and integrations.

> **Development status:** Active development. Features described as planned or in progress are not represented as completed capabilities.

## Project identity

- **Name:** Buddy
- **Agent ID:** AGENT-0001
- **Role:** Personal AI companion, thinking partner, and engineering partner
- **Owner and creator:** Greg
- **Runtime:** Independent backend
- **Current development environment:** Windows 11
- **Backend:** Python and FastAPI
- **Frontend:** Next.js and React
- **Persistence:** SQLite
- **AI provider:** Configurable through backend settings
- **Status:** Development

Buddy is a separate application and is not an employee or agent inside MY CREW.

## Current project structure

```text
agent-0001/
|-- agent/
|   |-- api/
|   |-- identity/
|   |-- learning/
|   |-- memory/
|   |-- database.py
|   |-- runtime.py
|   |-- tasks.py
|   `-- ...
|-- dashboard/
|   `-- frontend/
|-- tests/
|-- data/                 # Local runtime data; do not commit
|-- storage/              # Local application storage
|-- knowledge_base/
|-- deployment/
`-- README.md
```

The exact contents may evolve as development continues.

## Current implementation

The repository includes the following application foundations:

### Backend and runtime
- FastAPI application and API routes.
- Independent backend runtime.
- Configurable model-provider integration.
- Conversation and chat processing.
- System identity and operating instructions.
- Persistent SQLite storage.

### Tasks and memory
- Task records and task status.
- Manual task execution through the application API.
- Task results and execution timestamps.
- Persistent memory and conversation history.

**Important:** Ordinary task records and manual task execution are not the same as a recurring mission scheduler. A persistent, restart-safe recurring scheduler is still planned.

### Dashboard and interface
The frontend source includes:
- Main dashboard and system information.
- Task interface.
- Agent chat component.
- 3D residence environment.
- Contact directory component.
- Order-for-friend component.

The existence of a component does not necessarily mean every external integration or workflow is fully operational.

## AI provider and local-first development

Buddy is designed to support a locally hosted model provider where configured.

The current development setup has used:
- Ollama as a local model runtime.
- A locally installed Qwen model.
- A backend API bound to `127.0.0.1:8000`.
- A frontend development server on port `3000`.

Provider settings are configured on the backend. The active provider and model depend on the local environment configuration.

Never commit `.env`, API keys, credentials, private data, or local databases.

## Running the application on Windows

### Requirements

- Windows 11
- Python
- Node.js and npm
- Git
- A configured AI model provider

### Backend

Open PowerShell:

```powershell
Set-Location "C:\Users\ohlet\Documents\agent-0001"

.\.venv\Scripts\python.exe -m uvicorn agent.api.main:app --host 127.0.0.1 --port 8000
```

Backend health endpoint:

```text
http://127.0.0.1:8000/health
```

### Frontend

Open a second PowerShell window:

```powershell
Set-Location "C:\Users\ohlet\Documents\agent-0001\dashboard\frontend"

npm install
npm run dev
```

Open the local dashboard:

```text
http://localhost:3000
```

If port 3000 is already occupied, the development server may select another available port. Use the URL printed by the frontend server.

These are development instructions. Production deployment requires additional configuration and security review.

## Privacy and permissions

Buddy's intended operating model is independent reasoning within explicitly configured capabilities and permissions.

Current permission settings in the identity profile include:

| Capability | Configured status |
|---|---|
| Research and reasoning | Enabled |
| Task records | Enabled |
| Persistent memory | Enabled |
| External messages | Disabled |
| Purchases and payments | Disabled |
| Live trading | Disabled |
| Destructive file operations | Disabled |
| Approval for sensitive actions | Required |

Actual capabilities also depend on the tools and integrations implemented and enabled in the application.

Sensitive actions require Greg's approval. This includes external communications, purchases, payments, financial transactions, contracts, sharing private information, and destructive operations.

Buddy must not claim to have performed research, sent a message, completed a task, or taken an external action unless the application actually performed and verified that action.

## Planned development

The following are development goals, not claims that these systems are already operational.

### Recurring missions and Task Manager
- Persistent recurring schedules.
- Daily and weekday mission execution.
- Next-run timestamps and execution history.
- Retry and failure handling.
- Mission status, priority, and reporting.
- Approval queues for proposed external actions.

Planned research missions include job opportunities and application preparation, property searches, business development, financial market research, and AI and robotics innovation.

Job applications and property inquiries must remain subject to Greg's approval. Financial market activity is research and simulation only unless a separately approved capability is implemented.

### Intelligence and engineering
- Research tools and source tracking.
- AI and robotics experimentation.
- Engineering design and prototyping support.
- Knowledge organization and learning workflows.
- Business and revenue opportunity analysis.

### Integrations and autonomy
- Governed tool registry.
- Approved external data sources.
- Permission tiers and audit history.
- Backup and recovery verification.
- Security and performance monitoring.
- Controlled automation with a pause mechanism.

### Physical robotics
Long-term goals include computer vision, cameras and sensors, speech, mobility, manipulation, embedded systems, human-robot interaction, and a physical robotic platform.

A virtual residence or humanoid avatar does not mean a physical robot is currently operational.

## Testing

Run the backend test suite from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The current development checkpoint has passed **7 tests**. Deprecation warnings from dependencies and FastAPI may still appear.

Run tests again after making changes.

## Data and repository safety

Keep these items out of Git:

- `.env` and other secret configuration files.
- SQLite databases and private application data.
- API keys, passwords, and access tokens.
- Local backups and temporary files.
- Machine-specific runtime artifacts.

The local database is intended to remain runtime data rather than a source-controlled project file.

## Development principles

1. Preserve the independent identity of Agent-0001.
2. Keep Buddy's identity, memory, and permissions consistent.
3. Prefer local processing when the required local capabilities are available.
4. Never claim a capability that has not been implemented and verified.
5. Preserve existing working features when making changes.
6. Require approval for sensitive external actions.
7. Keep an auditable record of important system changes.
8. Test changes before committing and pushing them.

---

**Project:** Agent-0001
**Assistant:** Buddy
**Repository:** [GregLivin/agent-0001](https://github.com/GregLivin/agent-0001)
**Development status:** Active
