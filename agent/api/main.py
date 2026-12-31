from typing import Any, Literal
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from agent.config import settings
from agent.product_features import router as product_features_router, initialize_product_features
from agent.auth import COOKIE_NAME, password_matches, make_session, valid_session
from agent.database import initialize_database, get_connection
from agent.tasks import list_tasks, get_task, create_task, update_task_status
from agent.activity import record_activity
from agent.gmail_integration import router as gmail_router, initialize_gmail_schema
from agent.identity.service import load_profile
from agent.memory.service import create_memory, list_memories, deactivate_memory
from agent.contacts import list_contacts, get_contact, create_contact, update_contact, delete_contact
from agent.model_provider import ModelProviderError, model_is_configured
from agent.runtime import (
    create_conversation, get_conversation, list_conversations, get_messages,
    save_message, respond_to_conversation, execute_task_prompt,
)


from agent.scheduler import (
    initialize_scheduler,
    start_scheduler,
    stop_scheduler,
    create_mission,
    list_missions,
    set_mission_status,
    scheduler_status,
    is_globally_paused,
    set_global_pause,
    trigger_emergency_stop,
    clear_emergency_stop,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    initialize_product_features()
    initialize_gmail_schema()
    initialize_scheduler()
    start_scheduler()
    try:
        yield
    finally:
        await stop_scheduler()


app = FastAPI(
    title="Agent-0001 API",
    description="Local-first control API for Agent-0001.",
    version="0.2.0",
    lifespan=lifespan,
)
app.include_router(product_features_router)
app.include_router(gmail_router)

# Development origins only. Add trusted production origins only after authentication is implemented.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    priority: Literal["low", "normal", "high", "urgent"] = "normal"


class TaskStatusUpdate(BaseModel):
    status: Literal["pending", "in_progress", "completed", "failed"]
    result: str | None = Field(default=None, max_length=20000)


class MissionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    department: str = Field(default="General", max_length=100)
    priority: Literal["low", "normal", "high", "urgent"] = "normal"
    recurring_interval_minutes: int | None = Field(default=None, ge=5, le=10080)


class ConversationCreate(BaseModel):
    title: str = Field(default="New conversation", max_length=200)


class ChatRequest(BaseModel):
    conversation_id: int | None = None
    message: str = Field(min_length=1, max_length=12000)


class MemoryCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    category: str = Field(default="general", min_length=1, max_length=80)
    source: str = Field(default="founder", min_length=1, max_length=160)
    verification_status: Literal["verified", "unverified", "assumption", "plan"] = "unverified"
    confidence: float = Field(default=0.5, ge=0, le=1)
    source_uri: str = Field(default="", max_length=2000)



class ContactMethodInput(BaseModel):
    method_type: Literal[
        "phone", "email", "address", "website", "linkedin",
        "facebook", "x", "instagram", "whatsapp", "telegram",
        "signal", "zoom", "teams", "google_meet", "other"
    ]
    value: str = Field(min_length=1, max_length=2000)
    label: str = Field(default="", max_length=100)
    is_primary: bool = False
    source: str = Field(default="founder", max_length=160)


class ContactCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    contact_type: Literal["person", "business"] = "person"
    company: str = Field(default="", max_length=200)
    job_title: str = Field(default="", max_length=150)
    category: str = Field(default="general", max_length=100)
    notes: str = Field(default="", max_length=5000)
    preferred_contact: str = Field(default="", max_length=50)
    source: str = Field(default="founder", max_length=160)
    methods: list[ContactMethodInput] = Field(default_factory=list)


class ContactUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    contact_type: Literal["person", "business"] | None = None
    company: str | None = Field(default=None, max_length=200)
    job_title: str | None = Field(default=None, max_length=150)
    category: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=5000)
    preferred_contact: str | None = Field(default=None, max_length=50)
    methods: list[ContactMethodInput] | None = None


class ActivityHub:
    def __init__(self) -> None:
        self.connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.connections.discard(websocket)

    async def publish(self, event: dict[str, Any]) -> None:
        stale: list[WebSocket] = []
        for connection in list(self.connections):
            try:
                await connection.send_json(event)
            except Exception:
                stale.append(connection)
        for connection in stale:
            self.disconnect(connection)


hub = ActivityHub()




TRUSTED_BROWSER_ORIGINS = {
    "http://localhost:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:3001",
}

PUBLIC_HTTP_PATHS = {
    "/health",
    "/api/auth/login",
    "/api/auth/logout",
    "/api/auth/session",
    "/api/integrations/gmail/callback",
}


@app.middleware("http")
async def founder_session_guard(request: Request, call_next):
    path = request.url.path

    if request.method == "OPTIONS" or path in PUBLIC_HTTP_PATHS:
        return await call_next(request)

    if path.startswith("/api/"):
        cookie = request.cookies.get(COOKIE_NAME)
        authenticated = valid_session(
            cookie,
            settings.founder_session_secret,
            settings.founder_session_ttl_seconds,
        )
        if not authenticated:
            return JSONResponse(
                status_code=401,
                content={"detail": "Founder authentication required"},
            )

        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            origin = request.headers.get("origin")
            if settings.agent_env == "test" and not origin:
                pass
            elif origin not in TRUSTED_BROWSER_ORIGINS:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Request origin is not trusted"},
                )

    return await call_next(request)


class FounderLoginRequest(BaseModel):
    password: str = Field(min_length=1, max_length=1024)


@app.post("/api/auth/login")
async def founder_login(payload: FounderLoginRequest, response: Response):
    if not (
        settings.founder_password_salt
        and settings.founder_password_hash
        and settings.founder_session_secret
    ):
        raise HTTPException(
            status_code=503,
            detail="Founder authentication has not been configured",
        )

    if not password_matches(
        payload.password,
        settings.founder_password_salt,
        settings.founder_password_hash,
    ):
        raise HTTPException(status_code=401, detail="Invalid founder password")

    session_value = make_session(settings.founder_session_secret)
    response.set_cookie(
        key=COOKIE_NAME,
        value=session_value,
        max_age=settings.founder_session_ttl_seconds,
        httponly=True,
        secure=False,
        samesite="strict",
        path="/",
    )
    return {"authenticated": True}


@app.post("/api/auth/logout")
async def founder_logout(response: Response):
    response.delete_cookie(
        key=COOKIE_NAME,
        httponly=True,
        secure=False,
        samesite="strict",
        path="/",
    )
    return {"authenticated": False}


@app.get("/api/auth/session")
async def founder_session(request: Request):
    authenticated = valid_session(
        request.cookies.get(COOKIE_NAME),
        settings.founder_session_secret,
        settings.founder_session_ttl_seconds,
    )
    return {"authenticated": authenticated}


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "online", "agent_id": settings.agent_id, "agent_name": settings.agent_name,
            "model_configured": model_is_configured(), "runtime_version": app.version}


@app.get("/api/agent/profile")
def get_agent_profile() -> dict[str, Any]:
    return load_profile()


@app.get("/api/tasks")
def get_tasks() -> list[dict[str, Any]]:
    return list_tasks()


@app.post("/api/tasks", status_code=201)
async def post_task(payload: TaskCreate) -> dict[str, Any]:
    task = create_task(payload.title, payload.description, payload.priority)
    await hub.publish({"type": "task_created", "task": task})
    return task


@app.patch("/api/tasks/{task_id}")
async def patch_task(task_id: int, payload: TaskStatusUpdate) -> dict[str, Any]:
    task = update_task_status(task_id, payload.status, payload.result)
    await hub.publish({"type": "task_updated", "task": task})
    return task


@app.post("/api/tasks/{task_id}/run")
async def run_task(task_id: int) -> dict[str, Any]:
    task = get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if not model_is_configured():
        raise HTTPException(status_code=503, detail="AI model is not configured. Set LLM_API_KEY and LLM_MODEL locally.")
    task = update_task_status(task_id, "in_progress")
    await hub.publish({"type": "task_updated", "task": task})
    try:
        result = await execute_task_prompt(task["title"], task["description"])
        task = update_task_status(task_id, "completed", result)
        await hub.publish({"type": "task_updated", "task": task})
        return task
    except ModelProviderError as exc:
        task = update_task_status(task_id, "failed", str(exc))
        await hub.publish({"type": "task_updated", "task": task})
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/scheduler/status")
def get_scheduler_status() -> dict[str, Any]:
    return scheduler_status()


@app.post("/api/scheduler/pause-all")
async def pause_all_missions() -> dict[str, Any]:
    set_global_pause(True)
    status = scheduler_status()
    await hub.publish({"type": "scheduler_pause_changed", "globally_paused": True})
    return status


@app.post("/api/scheduler/emergency-stop")
async def emergency_stop_all_missions() -> dict[str, Any]:
    await trigger_emergency_stop()
    status = scheduler_status()
    await hub.publish({
        "type": "scheduler_emergency_stop",
        "emergency_stopped": True,
        "globally_paused": True,
    })
    return status


@app.post("/api/scheduler/clear-emergency-stop")
async def clear_scheduler_emergency_stop() -> dict[str, Any]:
    # The emergency latch can only be cleared by an authenticated founder.
    # Clearing it deliberately does NOT resume missions; global pause remains on.
    result = clear_emergency_stop()
    status = scheduler_status()
    await hub.publish({
        "type": "scheduler_emergency_stop_cleared",
        "emergency_stopped": False,
        "globally_paused": True,
    })
    return {**status, **result}


@app.post("/api/scheduler/resume-all")
async def resume_all_missions() -> dict[str, Any]:
    try:
        set_global_pause(False)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    status = scheduler_status()
    await hub.publish({"type": "scheduler_pause_changed", "globally_paused": False})
    return status


@app.get("/api/missions")
def get_missions(limit: int = 100) -> list[dict[str, Any]]:
    return list_missions(limit)


@app.post("/api/missions", status_code=201)
async def post_mission(payload: MissionCreate) -> dict[str, Any]:
    try:
        mission = create_mission(
            payload.title,
            payload.description,
            payload.department,
            payload.priority,
            payload.recurring_interval_minutes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await hub.publish({"type": "mission_created", "mission": mission})
    return mission


@app.post("/api/missions/{mission_id}/pause")
async def pause_mission(mission_id: int) -> dict[str, Any]:
    try:
        mission = set_mission_status(mission_id, "paused")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if mission is None:
        raise HTTPException(status_code=404, detail="Mission not found")
    await hub.publish({"type": "mission_updated", "mission": mission})
    return mission


@app.post("/api/missions/{mission_id}/resume")
async def resume_mission(mission_id: int) -> dict[str, Any]:
    try:
        mission = set_mission_status(mission_id, "queued")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if mission is None:
        raise HTTPException(status_code=404, detail="Mission not found")
    await hub.publish({"type": "mission_updated", "mission": mission})
    return mission


@app.get("/api/conversations")
def get_conversations(limit: int = 50) -> list[dict[str, Any]]:
    return list_conversations(limit)


@app.post("/api/conversations", status_code=201)
def post_conversation(payload: ConversationCreate) -> dict[str, Any]:
    return create_conversation(payload.title)


@app.get("/api/conversations/{conversation_id}/messages")
def get_conversation_messages(conversation_id: int, limit: int = 100) -> list[dict[str, Any]]:
    if get_conversation(conversation_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return get_messages(conversation_id, limit)


@app.post("/api/chat")
async def post_chat(payload: ChatRequest) -> dict[str, Any]:
    if not model_is_configured():
        raise HTTPException(status_code=503, detail="AI model is not configured. Set LLM_API_KEY and LLM_MODEL in your local .env file.")
    conversation = get_conversation(payload.conversation_id) if payload.conversation_id else None
    if payload.conversation_id and conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conversation is None:
        conversation = create_conversation(payload.message[:60])
    user_message = save_message(conversation["id"], "user", payload.message)
    try:
        answer = await respond_to_conversation(conversation["id"], payload.message)
    except ModelProviderError as exc:
        record_activity("chat_failed", f"{settings.agent_name} could not complete a chat response.", {"conversation_id": conversation["id"], "error": str(exc)})
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    assistant_message = save_message(conversation["id"], "assistant", answer)
    event = record_activity("assistant_response", f"{settings.agent_name} responded in a conversation.", {"conversation_id": conversation["id"], "message_id": assistant_message["id"]})
    await hub.publish({"type": "assistant_response", "conversation_id": conversation["id"], "message": assistant_message})
    return {"conversation": get_conversation(conversation["id"]), "user_message": user_message,
            "assistant_message": assistant_message, "activity": event}


@app.get("/api/memories")
def get_memories(q: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    return list_memories(q, limit)


@app.post("/api/memories", status_code=201)
async def post_memory(payload: MemoryCreate) -> dict[str, Any]:
    try:
        memory = create_memory(payload.content, payload.category, payload.source, payload.verification_status, payload.confidence, payload.source_uri)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await hub.publish({"type": "memory_saved", "memory": memory})
    return memory


@app.delete("/api/memories/{memory_id}")
async def delete_memory(memory_id: int) -> dict[str, bool]:
    deleted = deactivate_memory(memory_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Active memory not found")
    await hub.publish({"type": "memory_deactivated", "memory_id": memory_id})
    return {"success": True}


@app.get("/api/activity")
def get_activity(limit: int = 50) -> list[dict[str, Any]]:
    safe_limit = max(1, min(limit, 200))
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM activity ORDER BY id DESC LIMIT ?", (safe_limit,)).fetchall()
        return [dict(row) for row in rows]


@app.websocket("/ws/activity")
async def activity_socket(websocket: WebSocket) -> None:
    origin = websocket.headers.get("origin")
    cookie = websocket.cookies.get(COOKIE_NAME)
    authenticated = valid_session(
        cookie,
        settings.founder_session_secret,
        settings.founder_session_ttl_seconds,
    )
    if not authenticated or origin not in TRUSTED_BROWSER_ORIGINS:
        await websocket.close(code=1008)
        return

    await hub.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        hub.disconnect(websocket)


@app.post("/api/activity/demo", status_code=201)
async def create_demo_activity() -> dict[str, Any]:
    event = record_activity("agent_status", "Agent-0001 API is connected. This is a demo event, not an AI action.", {"source": "demo"})
    await hub.publish(event)
    return event



@app.get("/api/approvals")
def get_approval_requests(
    status: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    from agent.approvals import list_approval_requests

    try:
        return list_approval_requests(status=status, limit=limit)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/approvals/{approval_id}")
def get_approval_request_detail(approval_id: int) -> dict[str, Any]:
    from agent.approvals import get_approval_request

    item = get_approval_request(approval_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Approval request not found")
    return item


@app.get("/api/approvals/{approval_id}/events")
def get_approval_request_events(approval_id: int) -> list[dict[str, Any]]:
    from agent.approvals import get_approval_request, list_approval_events

    if get_approval_request(approval_id) is None:
        raise HTTPException(status_code=404, detail="Approval request not found")
    return list_approval_events(approval_id)


@app.post("/api/approvals/{approval_id}/decision")
async def decide_approval_request_route(
    approval_id: int,
    request: Request,
) -> dict[str, Any]:
    from agent.approvals import decide_approval_request

    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="A valid JSON body is required.") from exc

    if not isinstance(body, dict):
        raise HTTPException(status_code=422, detail="Request body must be an object.")

    if set(body) - {"decision", "decision_note"}:
        raise HTTPException(status_code=422, detail="Unexpected fields in decision request.")

    decision = body.get("decision")
    note = body.get("decision_note", "")

    if decision not in {"approved", "rejected"}:
        raise HTTPException(status_code=422, detail="Decision must be approved or rejected.")
    if not isinstance(note, str) or len(note) > 1000:
        raise HTTPException(status_code=422, detail="Decision note must be 1000 characters or fewer.")

    try:
        result = decide_approval_request(
            approval_id=approval_id,
            decision=decision,
            decided_by="founder",
            decision_note=note,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        message = str(exc)
        status_code = 404 if "not found" in message.lower() else 409
        raise HTTPException(status_code=status_code, detail=message) from exc

    await hub.publish({
        "type": "approval_decided",
        "approval_id": approval_id,
        "status": result["status"],
    })
    return result


@app.get("/api/contacts")
def get_contacts(q: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    return list_contacts(q, limit)


@app.get("/api/contacts/{contact_id}")
def get_contact_details(contact_id: int) -> dict[str, Any]:
    contact = get_contact(contact_id)
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


@app.post("/api/contacts", status_code=201)
async def post_contact(payload: ContactCreate) -> dict[str, Any]:
    contact = create_contact(payload.model_dump())
    await hub.publish({
        "type": "contact_created",
        "contact_id": contact["id"],
        "name": contact["name"]
    })
    return contact


@app.put("/api/contacts/{contact_id}")
async def put_contact(contact_id: int, payload: ContactUpdate) -> dict[str, Any]:
    data = payload.model_dump(exclude_unset=True)
    if data.get("methods") is None:
        data.pop("methods", None)

    contact = update_contact(contact_id, data)
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")

    await hub.publish({
        "type": "contact_updated",
        "contact_id": contact_id
    })
    return contact


@app.delete("/api/contacts/{contact_id}")
async def remove_contact(contact_id: int) -> dict[str, bool]:
    deleted = delete_contact(contact_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Contact not found")

    await hub.publish({
        "type": "contact_deleted",
        "contact_id": contact_id
    })
    return {"success": True}
