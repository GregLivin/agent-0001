from fastapi.testclient import TestClient
from agent.api.main import app
from agent.database import initialize_database

initialize_database()
client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["agent_id"] == "AGENT-0001"


def test_create_and_list_task():
    created = client.post("/api/tasks", json={"title": "Study Raspberry Pi agent architecture"})
    assert created.status_code == 201
    task = created.json()
    assert task["status"] == "pending"

    listed = client.get("/api/tasks")
    assert listed.status_code == 200
    assert any(item["id"] == task["id"] for item in listed.json())
