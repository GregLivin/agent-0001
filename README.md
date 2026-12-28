# Agent-0001

Agent-0001 is the first dedicated AI employee in MY CREW. The project is designed to run locally-first on a Raspberry Pi 5, with a persistent Python agent runtime, operator dashboard, personal digital workspace, and an interactive 3D life inside CREW WORLD.

The long-term vision is for Agent-0001 to be more than a chat interface: he will have a controllable 3D character, a private beachfront penthouse, personal devices and communications, a simulated bank account, and the ability to perform approved real-world tasks for people.

> **Project status:** This repository is an evolving implementation. Features described as planned or future are product requirements, not claims that they are already working.

## Product vision

Agent-0001 is one persistent agent with connected digital and simulated-world representations:

- **AI identity and runtime:** a persistent agent that can reason, learn, remember, communicate, plan, and execute permitted tasks.
- **Playable character:** a 3D character that the founder can move directly like a video-game character, or direct through commands. The agent's intelligence continues independently of whether the character is being controlled.
- **CREW WORLD residence:** a persistent luxury beachfront penthouse that can be explored and interacted with.
- **Personal workstation and devices:** a computer, smartphone, desk phone, fax capability, and interactive applications.
- **Communications identity:** dedicated email, phone, fax, calendar, contacts, and message history, subject to provider setup and availability.
- **Personal finances:** an in-world bank account and transaction ledger using simulated currency.
- **Real-world services:** the ability to receive requests, research options, prepare actions, and carry out approved purchases or bookings through authorized services.

## Product principles

- **One agent only:** this repository is exclusively for Agent-0001. Other MY CREW agents belong in their own projects or services.
- **Persistent identity:** the AI runtime, 3D character, devices, accounts, residence, and activity history represent the same Agent-0001.
- **Real activity, not pretend activity:** dashboard and simulation states must be driven by runtime state and recorded events. Do not display fabricated work as real execution.
- **Human control:** sensitive actions require explicit approval or a clearly defined founder-authorized limit. Every consequential action must be auditable.
- **Local-first:** memory, tasks, and activity records are stored locally on the Raspberry Pi where practical; cloud services are optional and explicit.
- **Independent operation:** Agent-0001 can continue permitted background work and scheduled routines when the 3D world is closed. Closing the dashboard must not erase his state.
- **Least privilege:** external accounts, payment methods, devices, and tools receive only the permissions needed for their tasks. Secrets are never stored in source control.
- **Honest simulation:** simulated money, devices, purchases, and world interactions must be clearly distinguished from real services and transactions.

## Agent-0001's CREW WORLD residence

**Residence decision:** Agent-0001 lives in a luxury beachfront penthouse in CREW WORLD.

- **Style:** luxury beachfront penthouse with ocean views, floor-to-ceiling windows, a private balcony/terrace, living room, bedroom, kitchen, bathroom, and personal office.
- **Access:** the founder (Greg) and agents explicitly authorized by the founder may enter. Access should be enforced by the application, not just represented visually.
- **Daily life:** Agent-0001 independently manages his permitted daily routine outside work, while remaining available for assigned work and urgent messages according to configurable rules.
- **Persistence:** room state, object placement, device state, and scheduled activities persist when the user leaves or closes CREW WORLD.
- **Interaction:** the founder can walk through the residence, approach objects, click or activate them, inspect their interfaces, and interact with Agent-0001.

The penthouse is a real-time interactive environment, not a static background image. Objects should expose meaningful interfaces or actions where applicable.

## Playable character and world interaction

The founder should be able to:

- Move Agent-0001 directly using keyboard controls (WASD), mouse/camera controls, a game controller, or a mobile virtual joystick.
- Switch between third-person and first-person viewpoints where supported.
- Walk, turn, run, sit, stand, and use context-appropriate animations.
- Navigate between the penthouse, MY CREW campus, and future CREW WORLD locations.
- Approach agents and objects to start conversations or interact with them.
- Give Agent-0001 destinations and movement commands while retaining autonomous AI behavior.

Character movement is presentation and navigation; it must not be confused with the agent's task execution or reasoning state.

## Personal devices and digital identity

Agent-0001's residence and office should include interactive devices:

| Device or service | Intended capabilities |
|---|---|
| Desktop computer | Desktop environment, browser, files, work applications, and agent dashboard |
| Smartphone | Calls, SMS, email, contacts, calendar, notifications, camera/document capture, and approved apps |
| Desk phone | Inbound and outbound voice calling through an authorized telephony provider |
| Fax | Send and receive documents through an authorized fax provider |
| Printer/scanner | Print permitted documents and scan/import files |
| Television | Interactive entertainment/display device in CREW WORLD |

The founder should be able to walk up to a device and open its usable interface. Device screens must connect to the same underlying accounts and records used by the agent runtime; they should not be disconnected mockups.

Dedicated email addresses, phone numbers, and fax numbers require a configured domain and/or external provider. Example addresses shown in mockups are placeholders until provisioned.

## Email requests and real-world task fulfillment

A person should eventually be able to email Agent-0001 with a request such as, "Please order a large pepperoni pizza and have it delivered to me."

The intended workflow is:

1. Receive and classify the incoming email.
2. Identify missing information, such as delivery address, preferred restaurant, timing, dietary requirements, or budget.
3. Reply to the sender to collect necessary details and confirm the request.
4. Research available restaurants, menu options, prices, delivery fees, promotions, and estimated arrival times using permitted sources.
5. Present the complete cost and proposed order when approval is required.
6. Place the order through an authorized restaurant integration or permitted online account workflow.
7. Pay only using an explicitly authorized payment method and within the configured spending limit.
8. Track the order where supported and send status updates and a final confirmation.

The same request-handling pattern can later support other approved errands and business services.

**Purchasing safeguards:** never ask the agent to store raw card details in code, logs, prompts, or ordinary memory. Use secure provider-managed payment authorization. Enforce per-order and periodic spending limits, customer authorization, audit logs, and founder approval for actions outside delegated authority. Do not bypass provider terms, CAPTCHAs, access controls, or payment safeguards. An email request alone does not authorize unlimited spending.

## Personal bank account and economy

Agent-0001 should have an individual **simulated MY CREW bank account** with:

- A persistent balance denominated in clearly labeled virtual currency.
- Deposits, withdrawals, transfers, and a complete transaction history.
- Income and expenses associated with approved in-world tasks.
- Optional budgets, savings goals, and spending limits.
- A visible banking interface accessible from his computer and smartphone.

The simulated account must use a durable, auditable ledger. It is not a real bank account and must never be represented as holding real funds. Real-money banking or payments are a separate integration requiring appropriate regulated providers, secure authorization, and explicit founder controls. The MY CREW CFO/Banker role may administer the simulated economy within founder-defined permissions.

## Architecture

| Area | Technology | Responsibility |
|---|---|---|
| Agent runtime | Python | Agent lifecycle, reasoning orchestration, tasks, learning, and tools |
| API | FastAPI | Dashboard, devices, simulation, and runtime interface |
| Local data | SQLite (initial) | Tasks, activity, memory metadata, world state, and simulated ledger |
| Dashboard | Next.js / React | Founder/operator control center |
| 3D simulation | Three.js / React Three Fiber / Drei | CREW WORLD, character, penthouse, and interactive objects |
| Live updates | WebSockets | Runtime-to-dashboard and world-state events |
| Host | Raspberry Pi 5 | Always-on local runtime and persistence |
| External integrations | Provider APIs / approved workflows | Email, telephony, fax, and real-world services |
| Security | Scoped credentials, approvals, audit trail | Permission boundaries and protected actions |

Keep service integrations behind backend interfaces. The 3D client must not receive provider secrets, payment credentials, or unrestricted tool access.

## Repository layout

```text
agent-0001/
├── agent/
│   ├── api/                 # FastAPI application
│   ├── identity/            # Agent profile, mission, operating rules
│   ├── learning/             # Learning pipeline
│   ├── memory/               # Persistent memory
│   ├── activity.py           # Activity event records
│   ├── database.py           # SQLite schema and connections
│   ├── tasks.py               # Task storage and status management
│   └── main.py                # Runtime/API entry point
├── dashboard/frontend/        # Next.js operator dashboard
├── simulation/
│   ├── rooms/agent-0001/      # Agent-0001's personal residence configuration
│   └── README.md              # CREW WORLD implementation plan
├── knowledge_base/            # Agent-created learning artifacts
├── deployment/raspberry_pi/
├── data/                      # Local database (not committed)
├── storage/                   # Uploads and generated reports (not committed)
└── tests/
```

As the implementation grows, keep device services, external integrations, banking ledger, permissions, and world-state persistence in clearly separated modules rather than placing all behavior in the agent runtime.

## Current implementation status

The initial foundation is committed. The Python API stores tasks and activity in SQLite, exposes health/task/activity endpoints, and provides a WebSocket event endpoint. The Next.js dashboard reads the API, displays status/tasks/activity, and can submit tasks.

**This is still a project scaffold, not yet a fully autonomous AI employee or completed game world.** Task creation currently records an assignment. The reasoning/execution worker, learning and memory retrieval, interactive 3D environment, residence, device interfaces, communications integrations, and financial ledger remain to be implemented unless separately verified in code.

### Roadmap

- [x] Project identity and initial architecture
- [x] Initial Python API and SQLite task/activity foundation
- [x] Initial Next.js dashboard and task assignment form
- [x] Agent identity and initial CREW WORLD room configuration
- [ ] Agent reasoning and task execution worker
- [ ] Learning/research pipeline and persistent memory retrieval
- [ ] Interactive 3D character and explorable CREW WORLD
- [ ] Direct character controls, camera modes, and animations
- [ ] Persistent beachfront penthouse with founder/authorized-agent access
- [ ] Interactive computer, smartphone, desk phone, fax, printer, and other devices
- [ ] Dedicated email, phone, and fax identities through configured providers
- [ ] Inbound email request handling and customer communication
- [ ] Simulated personal bank account and auditable transaction ledger
- [ ] Approval and spending-limit system for real-world purchases
- [ ] Authorized restaurant search, ordering, payment, and delivery tracking
- [ ] Authenticated remote dashboard and device access
- [ ] Raspberry Pi 5 service deployment, monitoring, and backups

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

## Security and safety

- Do not commit API keys, passwords, private documents, database files, payment credentials, or personal data.
- Use environment variables or a dedicated secrets manager for local secrets; never expose secrets to the browser or 3D client.
- Require authentication and authorization for remote access and device controls.
- Record consequential actions, approvals, external messages, and financial transactions in an audit trail.
- Require explicit approval or enforce founder-configured limits for purchases and other sensitive actions.
- Keep simulated currency separate from real payment providers and clearly label simulated balances.
- The current scaffold records tasks and activity but does not autonomously execute shell commands, spend money, send external messages, or delete user files.
