import sqlite3
import pytest
from fastapi.testclient import TestClient
from agent.api.main import app
from agent.config import settings
from agent.database import initialize_database


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "agent_data_dir", tmp_path / "agent-data")
    monkeypatch.setattr(settings, "llm_api_key", "")
    monkeypatch.setattr(settings, "llm_model", "")
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_identity(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["agent_id"] == "AGENT-0001"
    assert health.json()["model_configured"] is False
    profile = client.get("/api/agent/profile")
    assert profile.status_code == 200
    assert profile.json()["display_name"] == "Agent-0001"


def test_create_list_and_update_task(client):
    created = client.post("/api/tasks", json={"title": "Study agent architecture", "description": "Summarize the main components."})
    assert created.status_code == 201
    task = created.json()
    assert task["status"] == "pending"
    updated = client.patch(f"/api/tasks/{task['id']}", json={"status": "in_progress"})
    assert updated.status_code == 200
    assert updated.json()["started_at"] is not None
    completed = client.patch(f"/api/tasks/{task['id']}", json={"status": "completed", "result": "Architecture summary prepared."})
    assert completed.status_code == 200
    assert completed.json()["result"] == "Architecture summary prepared."
    assert completed.json()["completed_at"] is not None
    assert any(item["id"] == task["id"] for item in client.get("/api/tasks").json())


def test_persistent_memory_create_list_and_deactivate(client):
    created = client.post("/api/memories", json={"content": "Founder prefers local-first development.", "category": "preference"})
    assert created.status_code == 201
    memory_id = created.json()["id"]
    assert any(item["id"] == memory_id for item in client.get("/api/memories").json())
    assert client.delete(f"/api/memories/{memory_id}").status_code == 200
    assert all(item["id"] != memory_id for item in client.get("/api/memories").json())


def test_conversation_is_persistent_and_chat_requires_provider(client):
    conversation = client.post("/api/conversations", json={"title": "First conversation"})
    assert conversation.status_code == 201
    conversation_id = conversation.json()["id"]
    response = client.post("/api/chat", json={"conversation_id": conversation_id, "message": "Hello, Agent-0001."})
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"].lower()
    assert client.get(f"/api/conversations/{conversation_id}/messages").json() == []


def test_additive_migration_preserves_existing_task_data(tmp_path, monkeypatch):
    data_dir = tmp_path / "legacy-data"
    data_dir.mkdir()
    database_path = data_dir / "agent-0001.sqlite3"
    with sqlite3.connect(database_path) as connection:
        connection.execute("""CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'pending',
            priority TEXT NOT NULL DEFAULT 'normal', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        connection.execute("INSERT INTO tasks (title) VALUES ('Existing task must survive')")
        connection.execute("""CREATE TABLE activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL,
            message TEXT NOT NULL, details TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
    monkeypatch.setattr(settings, "agent_data_dir", data_dir)
    initialize_database()
    with sqlite3.connect(database_path) as connection:
        row = connection.execute("SELECT title, result, started_at, completed_at FROM tasks WHERE id = 1").fetchone()
    assert row[0] == "Existing task must survive"
    assert row[1] == ""
