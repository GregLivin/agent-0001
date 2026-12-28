# Agent-0001

## Quick access

- **[Open Agent-0001 Dashboard](http://localhost:3000)** — Start the local Windows launcher first; the dashboard opens at this address while the development server is running.
- **[Open CREW WORLD project](#crew-world-optional-realistic-game-and-exploration-client)** — Jump to the CREW WORLD design and development section. The Unreal Engine game is not deployed or playable yet; this link will be replaced with its game launch/download link when the first playable build is ready.

> **Note:** The dashboard link is a local development address, not a public website. It works on the computer running the app. A secure hosted dashboard URL can replace it after deployment.

Agent-0001 is the first dedicated AI employee in MY CREW. The project is designed to run locally-first on a Raspberry Pi 5, with a persistent Python agent runtime, operator dashboard, personal digital workspace, and an interactive 3D life inside CREW WORLD.

The long-term vision is for Agent-0001 to be an autonomous real-world AI employee with his own persistent identity, intelligence, memory, tools, communications, and authorized financial/business capabilities. CREW WORLD is a separate, optional 3D game and exploration client where the founder can visit and interact with a visual representation of Agent-0001 and his environment. The agent's real-world operations must never depend on the game being open.

> **Project status:** This repository is an evolving implementation. Features described as planned or future are product requirements, not claims that they are already working. The PWA and Windows launcher files are an initial installation/development foundation; they do not mean the app is already deployed publicly or that the agent is autonomous.

## 30-day MY CREW development sprint

**Sprint status: LOCKED**  
**Dates:** December 29, 2026 – January 27, 2027 (30 consecutive calendar days)  
**Schedule:** Full-time development, every day including weekends.  
**Planning target:** Approximately 8 focused development hours per day (about 240 hours total); actual hours and progress should be recorded daily.

### Sprint mission

Deliver a tested Agent-0001 MVP with persistent identity and memory, task planning and controlled execution, a founder dashboard, Messenger foundations, approvals and audit records, useful research/document capabilities, and an initial explorable CREW WORLD prototype. The real Agent-0001 runtime must remain independent of the dashboard and game.

This is an aggressive MVP target, not a promise that the entire MY CREW vision will be finished in 30 days. The seven-agent executive organization, full campus and residence, advanced Unreal Engine experience, live financial trading, and fully autonomous business operations remain later expansion work. Live financial actions must remain disabled until provider authorization, security, risk controls, testing, and founder approval are in place.

### Week 1 — Agent-0001 intelligence and foundation (December 29 – January 4)

| Day | Date | Assignment | Acceptance deliverable |
|---|---|---|---|
| 1 | Dec 29, 2026 | Inspect the complete repository, current code, dependencies, Git history, Windows environment, and startup scripts. Preserve existing working files and establish a safe checkpoint. | Verified project inventory, backup/checkpoint, and prioritized gap list. |
| 2 | Dec 30, 2026 | Finalize the implementation architecture for backend, frontend, database, AI runtime, integrations, security, and CREW WORLD. | Approved technical blueprint and module boundaries. |
| 3 | Dec 31, 2026 | Make the development environment reproducible; validate Python/Node versions, configuration, dependency installation, environment variables, and startup. | Documented, repeatable local startup. |
| 4 | Jan 1, 2027 | Implement Agent-0001's identity, personality/configuration, mission, operating rules, and persistent agent profile. | Agent identity loads consistently from stored configuration. |
| 5 | Jan 2, 2027 | Connect the selected AI model through a backend-only provider interface and implement conversation orchestration. | Agent can respond through the application without exposing provider secrets to the client. |
| 6 | Jan 3, 2027 | Implement persistent memory and conversation history with retrieval and clear data boundaries. | Memory and history survive application restarts and can be retrieved. |
| 7 | Jan 4, 2027 | Implement task records, task states, execution interface, results, and activity events. | Working task lifecycle with traceable status and results. |

**Week 1 acceptance test:** Submit a task, receive a reasoned response or execution result, restart the application, and verify Agent-0001's identity, memory, and task history persist.

### Week 2 — Task execution, safety, and founder dashboard (January 5–11)

| Day | Date | Assignment | Acceptance deliverable |
|---|---|---|---|
| 8 | Jan 5, 2027 | Implement multi-step task planning, task decomposition, progress tracking, and resumable execution. | Agent can represent a task as ordered steps and report progress. |
| 9 | Jan 6, 2027 | Build a backend tool registry with explicit schemas, allowlists, and per-tool permission checks. | Agent can invoke only registered and authorized tools. |
| 10 | Jan 7, 2027 | Implement founder approval requests, permission boundaries, action audit events, and rejection handling. | Restricted actions pause for approval and all decisions are recorded. |
| 11 | Jan 8, 2027 | Add validation, error handling, bounded retries, recovery behavior, and automated backend tests. | Critical backend paths have repeatable tests and safe failure behavior. |
| 12 | Jan 9, 2027 | Build the dashboard shell, navigation, Agent-0001 profile, and system-health/status views. | Usable dashboard foundation. |
| 13 | Jan 10, 2027 | Build the founder command/chat interface connected to the backend conversation service. | Founder can communicate with the real backend agent. |
| 14 | Jan 11, 2027 | Build task board, task detail/progress views, and activity feed. | Founder can assign and monitor tasks in the dashboard. |

**Week 2 acceptance test:** From the dashboard, assign a task, watch its progress, inspect its activity record, and verify that a restricted action cannot proceed without the required approval.

### Week 3 — Messenger and useful work capabilities (January 12–18)

| Day | Date | Assignment | Acceptance deliverable |
|---|---|---|---|
| 15 | Jan 12, 2027 | Add agent settings and founder controls for identity configuration, memory review, and runtime preferences. | Founder can inspect and manage supported agent settings. |
| 16 | Jan 13, 2027 | Implement Messenger data model and founder-to-Agent-0001 conversations with persistent history. | Founder inbox and Agent-0001 conversation work end to end. |
| 17 | Jan 14, 2027 | Add message delivery/read states, unread counts, and in-app notification events. | Messaging status and notifications update from persisted events. |
| 18 | Jan 15, 2027 | Add approval messages, report records, and safe attachment metadata/upload handling. | Messages can carry approval requests and supported files/reports. |
| 19 | Jan 16, 2027 | Integrate dashboard, Messenger, memory, tasks, and approval workflows; test cross-feature state consistency. | Core founder workflows function together. |
| 20 | Jan 17, 2027 | Add controlled web research and document-analysis workflows with explicit source/file access boundaries. | Agent can research and analyze permitted information and report sources/results. |
| 21 | Jan 18, 2027 | Add background task processing, scheduling primitives, startup recovery, and runtime health monitoring. | Background tasks can continue without an open dashboard and recover safely after restart. |

**Week 3 acceptance test:** Assign a multi-step research or document task, close the dashboard while the backend remains running, then reopen it and verify task progress, results, messages, and history.

### Week 4 — Integrations and CREW WORLD prototype (January 19–25)

| Day | Date | Assignment | Acceptance deliverable |
|---|---|---|---|
| 22 | Jan 19, 2027 | Integrate one real external service, prioritizing email or calendar according to available provider access and secure authorization. | One provider integration tested in a limited, permission-scoped workflow; otherwise a documented integration adapter ready for credentials. |
| 23 | Jan 20, 2027 | Build financial research/reporting foundations and a separate simulated or paper-trading workflow. Do not enable live trading. | Clearly labeled paper/simulation records and financial action audit design. |
| 24 | Jan 21, 2027 | Establish the first CREW WORLD scene, camera, environment, and walkable-space foundation. Prefer the existing React Three Fiber/Three.js scaffold for this 30-day prototype rather than making an unverified Unreal migration. | Initial 3D environment loads and is navigable. |
| 25 | Jan 22, 2027 | Add Agent-0001's initial character representation and walking/camera controls. | Founder can move and look around the prototype. |
| 26 | Jan 23, 2027 | Create a first-pass penthouse layout with representative rooms, furniture, and a small number of interactive objects. | Initial residence prototype is explorable. |
| 27 | Jan 24, 2027 | Connect the 3D client to the backend using authenticated, narrowly scoped interfaces for identity and real agent status. | CREW WORLD displays verified Agent-0001 state from the backend. |
| 28 | Jan 25, 2027 | Improve Windows startup, configuration checks, error reporting, setup instructions, and repeatability. | A clean Windows setup can start the application using documented steps. |

**Week 4 acceptance test:** Walk around the initial 3D residence, view Agent-0001's backend-derived status, and verify that closing the 3D client does not stop the agent runtime.

### Final validation and release (January 26–27)

| Day | Date | Assignment | Acceptance deliverable |
|---|---|---|---|
| 29 | Jan 26, 2027 | Run end-to-end tests, permissions/security review, backup and restore checks, restart/recovery tests, and bug fixing. | Release candidate with known issues documented. |
| 30 | Jan 27, 2027 | Complete final demonstration, user setup guide, release notes, GitHub version tag, and Windows installation package or documented launch process. | Agent-0001 MVP v0.1.0 release candidate and demonstration checklist. |

### Daily work rhythm

Target approximately eight focused hours per day, with breaks and flexibility for installation or long-running tests:

- **8:00–10:00 AM:** implement the day's primary feature.
- **10:00 AM–12:00 PM:** continue implementation and integration.
- **12:00–1:00 PM:** break.
- **1:00–3:00 PM:** complete feature work and connect dependent components.
- **3:00–5:00 PM:** test, debug, document, and commit verified changes to GitHub.

Times are suggested Houston/Central Time working hours and may be shifted without changing the daily deliverables.

### Daily completion rules

1. Inspect existing code before changing it; preserve working features and avoid unnecessary rewrites.
2. Define a test for each deliverable and run it before marking the day complete.
3. Never claim a feature works until it has been implemented and verified.
4. Commit coherent, tested changes to GitHub and keep the working branch recoverable.
5. Keep secrets, credentials, private files, and real financial data out of source control.
6. Record incomplete work, blockers, test results, and the next day's starting point.
7. Do not bypass security or approval requirements to meet the calendar. If a critical feature fails, fix or safely defer it and update the schedule transparently.

### Explicitly deferred beyond the 30-day MVP

- Seven executive agents and the complete MY CREW organizational hierarchy.
- Automated recruitment and provisioning of specialized agents.
- Full campus, conference room, and all agent residences in CREW WORLD.
- Complete five-bedroom penthouse detailing and advanced world interactions.
- Vehicle driving, boat operation, advanced physics, and full simulation systems.
- Full Unreal Engine 5 migration and high-fidelity game production.
- Live brokerage trading or autonomous movement of real money.
- Production-grade phone, SMS, fax, and all communications-provider integrations.
- Fully autonomous purchasing and business operations at scale.

These remain future roadmap items. Financial research and paper trading during the sprint must be isolated from real funds. Live financial activity requires separate founder authorization, provider approval, tested safeguards, strict limits, audit records, and an emergency stop.

### Sprint release acceptance criteria

The January 27 MVP is considered demonstrable only when the following have been verified:

- [ ] Agent-0001 has a persistent identity and configuration.
- [ ] Conversations and supported memory survive application restarts.
- [ ] Founder can create tasks and see task status, progress, and results.
- [ ] Agent can execute only registered tools within granted permissions.
- [ ] Sensitive actions pause for approval and create audit records.
- [ ] Messenger stores conversations and displays basic message states.
- [ ] At least one useful research or document-analysis workflow completes and reports its result.
- [ ] Background processing continues while the dashboard and CREW WORLD clients are closed, provided the backend host remains running.
- [ ] CREW WORLD prototype is walkable and displays backend-derived Agent-0001 identity/status.
- [ ] Windows setup and launch steps are documented and tested.
- [ ] Known limitations, security boundaries, and deferred features are documented honestly.

**Schedule reality:** This is a high-intensity, best-effort MVP sprint. Third-party account approval, hardware limitations, model/provider availability, and integration issues can affect delivery. The acceptance criteria and safety boundaries take priority over an arbitrary date.

---

## Week 1 implementation progress — foundation branch

The Week 1 implementation pass is committed on the `sprint/week-1-foundation` branch for review. The existing project was inspected before changes; existing dashboard, PWA, launcher, task, and activity foundations were preserved. GitHub Actions runs the backend test suite on Python 3.11, 3.12, and 3.13. The latest matrix run must finish successfully before merge; local Windows startup and live provider connectivity still require verification.

### Implemented in the sprint branch

- Canonical Agent-0001 identity loader backed by `agent/identity/profile.json`, mission, and operating rules.
- Expanded profile and operating boundaries. External messaging, purchases/payments, live trading, and destructive file operations are disabled in this MVP.
- Backend-only OpenAI-compatible chat-completions adapter. Provider URL, model, key, timeout, and temperature are configured through local environment variables.
- Persistent SQLite conversations and messages, plus explicit founder-managed persistent memory records with list/deactivate support.
- Agent runtime prompt assembly using identity, operating rules, recent conversation history, and a bounded set of saved memories.
- Task lifecycle fields for result, start time, and completion time; explicit task execution endpoint using the configured model.
- Additive SQLite schema migrations designed to preserve existing task/activity records.
- API routes for profile, conversations, chat, memories, and task execution.
- Windows bootstrap script, development setup guide, architecture document, and GitHub Actions backend test workflow.
- Expanded backend tests for identity, memory, conversation behavior, task lifecycle, mocked task execution, and legacy database migration.

### Current limitations and verification status

- The provider adapter is implemented for OpenAI-compatible APIs; no API key or model has been provisioned in the repository. Configure credentials only in a private local `.env` file. A mocked provider test validates chat/task orchestration without making a billable external model call.
- Without `LLM_API_KEY` and `LLM_MODEL`, chat and model-backed task execution intentionally return a configuration error instead of fabricating AI responses.
- Task execution currently sends a task prompt to the model and stores the returned text. It does not yet have a general-purpose tool registry, web browser, shell executor, external messaging, or autonomous background worker.
- Persistent memory is explicitly saved and retrieved from SQLite. Automatic memory extraction, embeddings, semantic retrieval, and memory governance are future work.
- The development API remains unauthenticated and loopback-only. Do not expose it to the public internet or use it for real financial actions.
- Code changes on the sprint branch still require dependency installation and execution on the Windows development machine. GitHub source updates alone do not prove local startup, provider connectivity, or runtime behavior.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md) for the implementation boundary and Windows setup steps.

---

## Product vision

Agent-0001 is one persistent agent with connected digital and simulated-world representations:

- **AI identity and runtime:** a persistent agent that can reason, learn, remember, communicate, plan, and execute permitted tasks.
- **Playable character:** a 3D character that the founder can move directly like a video-game character, or direct through commands. The agent's intelligence continues independently of whether the character is being controlled.
- **CREW WORLD residence:** a persistent luxury beachfront penthouse that can be explored and interacted with.
- **Personal workstation and devices:** a computer, smartphone, desk phone, fax capability, and interactive applications.
- **Communications identity:** dedicated email, phone, fax, calendar, contacts, and message history, subject to provider setup and availability.
- **Financial and business operations:** securely connect to approved real-world financial and brokerage services so Agent-0001 can research, trade, manage authorized activities, and report results within founder-defined permissions and risk limits.
- **Optional game economy:** a separate simulated in-world account may be used for CREW WORLD gameplay, but it is not a real bank account and must never be confused with actual money.
- **Real-world services:** receive requests, research options, communicate, and carry out authorized purchases, bookings, trading, and other approved activities through secure integrations.

## Product principles

- **One agent only:** this repository is exclusively for Agent-0001. Other MY CREW agents belong in their own projects or services.
- **Persistent identity:** the AI runtime, 3D character, devices, accounts, residence, and activity history represent the same Agent-0001.
- **Real activity, not pretend activity:** dashboard and simulation states must be driven by runtime state and recorded events. Do not display fabricated work as real execution.
- **Human control:** sensitive actions require explicit approval or a clearly defined founder-authorized limit. Every consequential action must be auditable.
- **Local-first:** memory, tasks, and activity records are stored locally on the Raspberry Pi where practical; cloud services are optional and explicit.
- **Independent operation:** Agent-0001's AI runtime and authorized real-world work continue when CREW WORLD, the dashboard, or the founder's phone is closed or offline. The game is never the agent's brain or execution environment.
- **Least privilege:** external accounts, payment methods, devices, and tools receive only the permissions needed for their tasks. Secrets are never stored in source control.
- **Honest simulation:** simulated money, devices, purchases, and world interactions must be clearly distinguished from real services and transactions.
- **One shared agent:** the iPhone app, Windows dashboard, and future CREW WORLD clients connect to the same authenticated Agent-0001 runtime and persistent records; they must not create separate agent identities or memories.


## Foundational architecture decision: Agent-0001 is not the game

This is a core product requirement and takes precedence over any wording that could imply the game is the agent:

- **Agent-0001 is the primary system.** His identity, AI reasoning, memory, learning, task execution, communications, integrations, financial permissions, and persistent records live in an independent backend/runtime.
- **CREW WORLD is a separate optional game/exploration experience.** It visualizes Agent-0001 and his world. It is a client connected to the agent through authenticated APIs and events; it is not his brain.
- **The agent must operate without the game.** Closing CREW WORLD, closing the dashboard, shutting down the founder's iPhone, or leaving the game must not stop Agent-0001's permitted background work. The runtime must be hosted independently and remain available according to its deployment and uptime configuration.
- **One persistent identity and source of truth.** The game, Windows dashboard, and iPhone companion experience read and update authorized shared state through the backend. They must not create separate copies of Agent-0001's identity, memory, finances, or task history.
- **World simulation is distinct from real execution.** A character animation or in-game action must never be presented as proof that a real-world task, trade, purchase, or communication occurred. Real actions require backend execution and recorded confirmations.

### Real-world currency, trading, and financial authority

Agent-0001 is intended to be able to use real financial services and real currency on the founder's behalf when explicitly authorized. This is not the same as the optional simulated CREW WORLD game economy.

Intended capabilities, subject to provider support, legal requirements, testing, and granted permissions:

- Connect to founder-approved brokerage and financial accounts using secure, provider-supported authorization.
- Research markets, securities, business opportunities, and relevant information.
- Develop and evaluate trading strategies, including paper trading before any live trading is enabled.
- Execute trades only when the founder has explicitly enabled live trading and defined the permitted account, instruments, strategy scope, capital allocation, order limits, and risk boundaries.
- Track positions, orders, balances, realized/unrealized performance, fees, and transaction history where the provider exposes those records.
- Provide reports, explanations, alerts, and a complete audit trail of recommendations, approvals, submitted orders, provider responses, and outcomes.
- Support other authorized real-world financial and business activities through separately approved integrations.

**Mandatory financial safeguards:**

1. Begin with paper trading and test the complete workflow before enabling live orders.
2. Require explicit founder authorization before connecting an account or enabling live trading.
3. Enforce least-privilege account access, allowed instruments, capital allocation, maximum order size, daily/periodic loss limits, and other founder-defined risk controls.
4. Provide a founder-accessible emergency stop and a way to revoke credentials and trading authority.
5. Require additional approval for actions outside the delegated scope or above configured thresholds.
6. Keep credentials in a secure secrets manager or provider authorization flow. Never put passwords, API secrets, access tokens, or raw payment-card data in source control, browser/game code, prompts, logs, or ordinary agent memory.
7. Record every consequential financial action and provider response in a tamper-resistant or access-controlled audit history.
8. Clearly distinguish research and recommendations from submitted orders, filled trades, settled transactions, and verified balances.
9. Never promise profits or imply that autonomous trading is risk-free. The founder retains ultimate authority and can suspend the agent's financial permissions.

The agent's ability to trade is a product requirement, not a feature currently implemented by this repository. Brokerage availability, provider terms, jurisdictional rules, and any applicable legal or regulatory obligations must be evaluated before deployment.

## CREW WORLD: optional realistic game and exploration client

CREW WORLD exists so the founder can play, walk around, explore, and interact with Agent-0001's digital environment. It is not required for the agent to think or work.

### Proposed game technology

**Unreal Engine 5 is the preferred candidate for the high-fidelity game client**, subject to a hardware and workflow check. It is intended for realistic environments, materials, lighting, character presentation, animation, and future interactive vehicles. The current Next.js/Three.js project remains the existing dashboard and web-based prototype foundation; adopting Unreal Engine does not mean the current game is already built or that the web client must be discarded.

The game should communicate with the independent Agent-0001 backend through authenticated, narrowly scoped APIs and real-time events. Do not embed model-provider keys, brokerage credentials, payment credentials, or unrestricted agent tools in the Unreal client.

### First exploration milestone

The first playable milestone is deliberately limited to walking and looking around:

- Load into the penthouse/world and freely explore on foot.
- Walk through the residence, library/office, kitchen, dining room, bedrooms, garage, and driveway.
- Walk around and visually inspect the truck, sports car, and boat.
- Explore the beachfront surroundings and view the property from different camera angles.
- Approach Agent-0001 and interact with him through the connected agent runtime.
- Save the founder's exploration location and persistent world state.
- Show Agent-0001's current status based on real backend state, without fabricating activity.

Driving, boating, vehicle physics, advanced NPC behavior, and other gameplay systems are later milestones. Do not block the first walkable prototype on those features.

### Agent autonomy versus character activity

Agent-0001 may have a 3D body and simulated daily-life behaviors in CREW WORLD, but the body is only a representation. The real AI runtime remains independent. When the game is running, it may display his current activity and allow the founder to observe or interact with him. When the game is closed, his authorized real-world work continues. Any simulated personal routine or movement must be clearly distinguished from verified real-world activity.


## Supported founder devices

The project is intended to provide two founder-facing clients over the same backend:

1. **iPhone:** an installable Progressive Web App (PWA) with an Agent-0001 Home Screen icon. The first version is designed for private use through Safari's Add to Home Screen flow.
2. **Windows 11:** a browser-based dashboard with a desktop shortcut and a local development launcher. The full source remains in this repository and can be edited in VS Code.

The PWA is the first low-cost installation path; it is not an App Store app. iPhone Home Screen installation requires the dashboard to be served from a secure HTTPS address. A local development server on the laptop is useful for testing, but it is not automatically reachable from the iPhone when the laptop is away or asleep. Remote use requires a deployed frontend, authenticated backend access, and a secure network path. Do not expose the development API directly to the public internet.

The PWA foundation currently includes a web app manifest, an Agent-0001 SVG icon, a service-worker registration component, and a small app-shell cache. This provides the starting point for installability and limited offline shell behavior. It does **not** yet provide native iOS capabilities, guaranteed background execution, push notifications, or offline access to live agent data. Those require separate implementation and device testing. For the most reliable iPhone Home Screen icon across iOS versions, add and verify a dedicated PNG Apple touch icon before calling the installation experience complete.

### Install on iPhone (once hosted securely)

1. Open the deployed Agent-0001 HTTPS address in Safari.
2. Tap the Share button.
3. Choose **Add to Home Screen**.
4. Confirm the name and tap **Add**.
5. Launch Agent-0001 from its new Home Screen icon.

The PWA can be installed without App Store distribution or an Apple Developer membership. Hosting, a domain, AI model usage, and external services may have separate costs; free hosting tiers and local hosting have limitations.

### Windows desktop shortcut

The repository includes a Windows development launcher and a PowerShell shortcut creator:

- `start_agent_windows.bat` starts the local FastAPI API and Next.js development server in separate terminal windows, then opens the dashboard in the browser.
- `deployment/windows/create_desktop_shortcut.ps1` creates an `Agent-0001` shortcut on the current Windows user's Desktop.

Before using the launcher, install the Python and Node dependencies as described below. From the repository root, run PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\deployment\windows\create_desktop_shortcut.ps1
```

This is a developer launcher, not a packaged native Windows installer. Keep both service terminal windows open while using the local dashboard. Closing the browser does not itself stop the backend process.

## Agent-0001's CREW WORLD residence

**Residence decision:** Agent-0001's CREW WORLD residence is a luxury five-bedroom beachfront penthouse.

- **Rooms and spaces:** five bedrooms (including a master bedroom and Bedroom 2), a library/private office, kitchen, dining room, and the remaining bedrooms to be designed as the environment is built.
- **Property features:** oceanfront setting, ocean views, floor-to-ceiling windows, a three-car garage, and a big private driveway. A private waterfront boat access/dock can be designed as the property layout is finalized.
- **Personal vehicles:** a truck, a sports car, and a personal boat. These are initially visual/explorable assets; driving, boating, and vehicle simulation can be implemented in a later phase.
- **Access:** the founder (Greg) and agents explicitly authorized by the founder may enter. Access should be enforced by the application, not just represented visually.
- **Daily life:** Agent-0001 independently manages his permitted daily routine outside work, while remaining available for assigned work and urgent messages according to configurable rules.
- **Persistence:** room state, object placement, device state, and scheduled activities persist when the user leaves or closes CREW WORLD.
- **Interaction:** the founder can walk through the residence, approach objects, click or activate them, inspect their interfaces, and interact with Agent-0001.

The penthouse is intended to become a realistic, real-time interactive environment, not a static background image. The first vehicle milestone is visual presence and free exploration: the founder can walk around the property, garage, driveway, and waterfront and approach/inspect the truck, sports car, and boat. Vehicle operation is explicitly deferred to a later milestone. Objects should expose meaningful interfaces or actions where applicable.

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

CREW WORLD may eventually include an optional individual **simulated MY CREW game account** with:

- A persistent balance denominated in clearly labeled virtual currency.
- Deposits, withdrawals, transfers, and a complete transaction history.
- Income and expenses associated with approved in-world tasks.
- Optional budgets, savings goals, and spending limits.
- A visible banking interface accessible from his computer and smartphone.

The simulated game account, if implemented, must use a durable, auditable ledger. It is not a real bank account and must never be represented as holding real funds. It is separate from Agent-0001's real-world financial capabilities. Real-money banking, brokerage, trading, and payments require approved regulated providers, secure account authorization, explicit founder-defined scope, risk controls, and auditable records. Never represent simulated currency as real money or mix simulated balances with real account balances.

## Architecture

| Area | Technology | Responsibility |
|---|---|---|
| Agent runtime | Python | Agent lifecycle, reasoning orchestration, tasks, learning, and tools |
| API | FastAPI | Dashboard, devices, simulation, and runtime interface |
| Local data | SQLite (initial) | Tasks, activity, memory metadata, world state, and simulated ledger |
| Dashboard / PWA | Next.js / React | Responsive iPhone and Windows founder control center |
| PWA installation | Web manifest + service worker | Home Screen installation foundation and app-shell caching |
| 3D simulation (current scaffold) | Three.js / React Three Fiber / Drei | Existing web-based 3D foundation; may remain useful for lightweight previews and prototypes |
| High-fidelity game client (proposed) | Unreal Engine 5 | Realistic CREW WORLD environment, character, penthouse, beach, vehicles, lighting, and exploration |
| Agent/game bridge | Authenticated backend API + event/state interfaces | Connects the game to Agent-0001's runtime without putting agent secrets or unrestricted tools in the game client |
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
├── dashboard/frontend/
│   ├── app/                  # Next.js pages and layouts
│   └── public/
│       ├── manifest.json     # PWA install metadata
│       ├── sw.js             # Service worker / app-shell cache
│       └── agent-0001-icon.svg
├── simulation/
│   ├── rooms/agent-0001/      # Agent-0001's personal residence configuration
│   └── README.md              # CREW WORLD implementation plan
├── knowledge_base/            # Agent-created learning artifacts
├── deployment/
│   ├── raspberry_pi/
│   └── windows/               # Windows desktop shortcut setup
├── start_agent_windows.bat    # Local Windows development launcher
├── data/                      # Local database (not committed)
├── storage/                   # Uploads and generated reports (not committed)
└── tests/
```

As the implementation grows, keep device services, external integrations, banking ledger, permissions, and world-state persistence in clearly separated modules rather than placing all behavior in the agent runtime.

## Current implementation status

The initial foundation and the Week 1 backend foundation are committed. The Python API stores tasks, activity, conversations, messages, and explicit memories in SQLite; exposes health, identity, task, conversation, chat, memory, and activity endpoints; and provides a WebSocket event endpoint. Model-backed chat and task execution use a backend-only OpenAI-compatible adapter when local provider settings are configured. The Next.js dashboard remains the existing task/status/activity client; dashboard chat and memory screens are part of the next UI phase.

The repository now also includes the first PWA installation foundation (manifest, SVG app icon, service worker registration, and app-shell cache) plus Windows development-launcher and desktop-shortcut scripts. These files have been added to source control but still need local setup, browser/device testing, and secure HTTPS deployment before the iPhone install flow is usable.

**This is still an early MVP foundation, not yet a fully autonomous AI employee or completed game world.** Chat and task execution call a configured language model and persist text results; they do not yet have a general tool registry, external browser, shell executor, durable background worker, or autonomous learning pipeline. Memory is explicitly saved and included in bounded prompt context; semantic search and automatic memory extraction are not implemented. The interactive 3D environment, residence, device interfaces, communications integrations, and financial ledger remain future work.

### Roadmap

- [x] Project identity and initial architecture
- [x] Initial Python API and SQLite task/activity foundation
- [x] Initial Next.js dashboard and task assignment form
- [x] Agent identity and initial CREW WORLD room configuration
- [x] PWA manifest, SVG icon, and service-worker registration foundation
- [x] Windows development launcher and desktop shortcut script
- [ ] Add and verify a dedicated PNG Apple touch icon
- [ ] Test responsive dashboard layout on iPhone and Windows
- [ ] Deploy frontend to a secure HTTPS address and configure authenticated remote API access
- [ ] Add native/push notification support where required
- [x] Agent-0001 identity profile loader and operating prompt
- [x] Backend-only OpenAI-compatible model adapter and conversation orchestration
- [x] Persistent SQLite conversations and messages
- [x] Explicit persistent memory create/list/deactivate and bounded prompt retrieval
- [x] Task lifecycle result/start/completion fields and model-backed task execution endpoint
- [x] Additive SQLite migrations preserving existing task/activity records
- [x] Backend API tests and GitHub Actions matrix for Python 3.11, 3.12, and 3.13
- [x] Windows bootstrap script and development/architecture documentation
- [ ] Durable background task worker and restart-safe queue
- [ ] Learning/research pipeline and persistent memory retrieval
- [ ] Define and test the independent Agent-0001 runtime lifecycle and background execution
- [ ] Unreal Engine 5 feasibility check against the development PC's CPU, GPU, RAM, and storage
- [ ] Create a separate Unreal Engine 5 CREW WORLD client and authenticated backend bridge
- [ ] First walkable CREW WORLD prototype with camera and character controls
- [ ] Five-bedroom beachfront penthouse with library/office, master bedroom, Bedroom 2, kitchen, dining room, three-car garage, and big driveway
- [ ] Add truck, sports car, and boat as inspectable visual assets
- [ ] Persistent beachfront penthouse with founder/authorized-agent access
- [ ] Interactive computer, smartphone, desk phone, fax, printer, and other devices
- [ ] Dedicated email, phone, and fax identities through configured providers
- [ ] Inbound email request handling and customer communication
- [ ] Optional simulated CREW WORLD account and auditable virtual-currency ledger (separate from real finances)
- [ ] Secure financial/brokerage provider integration with paper-trading mode
- [ ] Founder-authorized live trading controls, capital allocation, risk limits, emergency stop, and audit trail
- [ ] Approval and spending-limit system for real-world purchases and other sensitive activities
- [ ] Authorized restaurant search, ordering, payment, and delivery tracking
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
