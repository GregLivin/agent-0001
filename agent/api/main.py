from typing import Any, Literal
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agent.config import settings
from agent.database import initialize_database, get_connection
from agent.tasks import list_tasks, get_task, create_task, update_task_status
from agent.activity import record_activity
from agent.identity.service import load_profile
from agent.memory.service import create_memory, list_memories, deactivate_memory
from agent.contacts import list_contacts, get_contact, create_contact, update_contact, delete_contact
from agent.model_provider import ModelProviderError, model_is_configured
from agent.runtime import (
    create_conversation, get_conversation, list_conversations, get_messages,
    save_message, respond_to_conversation, execute_task_prompt,
)

app = FastAPI(title="Agent-0001 API", description="Local-first control API for Agent-0001.", version="0.2.0")

# Development origins only. Add trusted production origins only after authentication is implemented.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=False,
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


class ConversationCreate(BaseModel):
    title: str = Field(default="New conversation", max_length=200)


class ChatRequest(BaseModel):
    conversation_id: int | None = None
    message: str = Field(min_length=1, max_length=12000)


class MemoryCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    category: str = Field(default="general", min_length=1, max_length=80)
    source: str = Field(default="founder", min_length=1, max_length=80)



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


@app.on_event("startup")
def on_startup() -> None:
    initialize_database()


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
        memory = create_memory(payload.content, payload.category, payload.source)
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
    await hub.connect(websocket)
    try:
        while True:
            # Client messages are deliberately not interpreted as agent commands.
            await websocket.receive_text()
    except WebSocketDisconnect:
        hub.disconnect(websocket)


@app.post("/api/activity/demo", status_code=201)
async def create_demo_activity() -> dict[str, Any]:
    event = record_activity("agent_status", "Agent-0001 API is connected. This is a demo event, not an AI action.", {"source": "demo"})
    await hub.publish(event)
    return event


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
