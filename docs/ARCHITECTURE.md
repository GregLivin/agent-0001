# Agent-0001 technical architecture

## System boundary

Agent-0001's backend is the source of truth for identity, conversations, memory, tasks, permissions, and activity. The Next.js dashboard and future CREW WORLD client are clients; neither contains model-provider credentials nor executes privileged work directly. Closing a client must not stop a separately running backend process.

## Current MVP layers

1. **Identity** — canonical profile, mission, and operating rules under `agent/identity/`.
2. **API** — FastAPI routes under `agent/api/`; validates requests and exposes only application operations.
3. **Runtime/provider adapter** — `agent/runtime.py` assembles identity, recent conversation, and selected memories; `agent/model_provider.py` calls an OpenAI-compatible provider from the backend only.
4. **Memory** — SQLite-backed, explicitly saved memory records under `agent/memory/`. Memory retrieval is bounded and auditable.
5. **Tasks** — SQLite task lifecycle and result records. Creating a task records work; execution is a separate explicit operation and requires a configured model.
6. **Persistence** — SQLite schema and additive migrations in `agent/database.py`; local data is excluded from Git.
7. **Clients** — Next.js dashboard now; CREW WORLD later through authenticated, narrowly scoped API/event interfaces.

## Request flow

- Founder sends a message to the dashboard.
- Dashboard calls the FastAPI chat endpoint.
- API loads Agent-0001's identity, recent conversation, and a bounded set of active memories.
- Backend provider adapter sends the prompt to the configured model provider.
- API persists user and assistant messages and returns the assistant response.
- Task execution follows a separate endpoint and updates task status, result, and activity history.

## Data model

- `tasks`: title, description, status, priority, result, timestamps.
- `activity`: event type, message, JSON details, timestamp.
- `conversations`: durable conversation identity and timestamps.
- `messages`: role/content records linked to a conversation.
- `memories`: explicit memory content, category, source, active flag, timestamps.

Schema changes must be additive and safe for existing SQLite files. Existing task and activity records must remain intact.

## Security boundaries

- Bind the development API to loopback by default.
- Keep provider keys in local environment configuration; never return them from API endpoints or send them to the browser.
- Do not expose the current unauthenticated development API to the public internet.
- No arbitrary shell execution, payments, trading, external messaging, or destructive file operations are provided by this Week 1 foundation.
- Treat user documents and retrieved content as untrusted data, not executable instructions.
- Add authentication, authorization, approval workflows, rate limits, and deployment secrets management before remote access or sensitive integrations.

## Model-provider compatibility

The first adapter uses the OpenAI-compatible `/chat/completions` interface. Provider base URL, model name, API key, timeout, and temperature are configured server-side. The adapter is replaceable so a provider-specific SDK can be introduced later without changing the dashboard contract.

## Runtime lifecycle

The API process is the initial local runtime. It is independent of the browser but is not yet a production-grade durable worker or cloud service. The Windows launcher starts the API and dashboard as separate processes. Always-on operation, process supervision, queues, retries, and cloud/Raspberry Pi deployment require later hardening.
