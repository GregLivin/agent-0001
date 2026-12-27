from typing import Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agent.config import settings
from agent.database import initialize_database, get_connection
from agent.tasks import list_tasks, create_task, update_task_status
from agent.activity import record_activity

app = FastAPI(
    title="Agent-0001 API",
    description="Local-first control API for Agent-0001.",
    version="0.1.0",
)

# Development origins only. Add a trusted production origin when remote access is configured.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    priority: str = "normal"


class TaskStatusUpdate(BaseModel):
    status: str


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
def health() -> dict[str, str]:
    return {"status": "online", "agent_id": settings.agent_id, "agent_name": settings.agent_name}


@app.get("/api/tasks")
def get_tasks() -> list[dict[str, Any]]:
    return list_tasks()


@app.post("/api/tasks", status_code=201)
async def post_task(payload: TaskCreate) -> dict[str, Any]:
    task = create_task(payload.title.strip(), payload.description, payload.priority)
    await hub.publish({"type": "task_created", "task": task})
    return task


@app.patch("/api/tasks/{task_id}")
async def patch_task(task_id: int, payload: TaskStatusUpdate) -> dict[str, Any]:
    task = update_task_status(task_id, payload.status)
    await hub.publish({"type": "task_updated", "task": task})
    return task


@app.get("/api/activity")
def get_activity(limit: int = 50) -> list[dict[str, Any]]:
    safe_limit = max(1, min(limit, 200))
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM activity ORDER BY id DESC LIMIT ?", (safe_limit,)
        ).fetchall()
        return [dict(row) for row in rows]


@app.websocket("/ws/activity")
async def activity_socket(websocket: WebSocket) -> None:
    await hub.connect(websocket)
    try:
        while True:
            # Keep the connection open; client messages are not commands.
            await websocket.receive_text()
    except WebSocketDisconnect:
        hub.disconnect(websocket)


@app.post("/api/activity/demo", status_code=201)
async def create_demo_activity() -> dict[str, Any]:
    event = record_activity(
        "agent_status",
        "Agent-0001 API is connected. This is a demo event, not an AI action.",
        {"source": "demo"},
    )
    await hub.publish(event)
    return event
