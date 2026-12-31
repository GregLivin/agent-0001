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
    monkeypatch.setattr(settings, "agent_env", "test")
    monkeypatch.setattr(settings, "founder_password_salt", "00112233445566778899aabbccddeeff")
    monkeypatch.setattr(settings, "founder_password_hash", 'a792d4f5e87173ba7d3d770bdc1bfe0df319e7be5a7c3fd80f760da1da868b94')
    monkeypatch.setattr(settings, "founder_session_secret", "test-only-session-secret-not-for-production")
    monkeypatch.setattr(settings, "founder_session_ttl_seconds", 43200)
    with TestClient(app) as test_client:
        login = test_client.post(
            "/api/auth/login",
            json={"password": "test-founder-password"},
        )
        assert login.status_code == 200
        yield test_client


def test_health_and_identity(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["agent_id"] == "AGENT-0001"
    assert health.json()["model_configured"] is False
    profile = client.get("/api/agent/profile")
    assert profile.status_code == 200
    assert profile.json()["display_name"] == "Buddy"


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


def test_chat_saves_exchange_and_uses_persistent_memory(client, monkeypatch):
    memory = client.post("/api/memories", json={"content": "Founder calls the project MY CREW.", "category": "project"})
    assert memory.status_code == 201
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(settings, "llm_model", "test-model")
    captured = {}

    async def fake_completion(messages):
        captured["messages"] = messages
        return "Hello, founder. I am Agent-0001."

    monkeypatch.setattr("agent.runtime.generate_completion", fake_completion)
    response = client.post("/api/chat", json={"message": "Introduce yourself."})
    assert response.status_code == 200
    payload = response.json()
    assert payload["assistant_message"]["content"] == "Hello, founder. I am Agent-0001."
    assert "MY CREW" in captured["messages"][0]["content"]
    assert len(client.get(f"/api/conversations/{payload['conversation']['id']}/messages").json()) == 2


def test_task_run_executes_and_persists_result(client, monkeypatch):
    # This fixture starts paused; explicitly resume its isolated test scheduler.
    resumed = client.post("/api/scheduler/resume-all")
    assert resumed.status_code == 200
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(settings, "llm_model", "test-model")

    async def fake_completion(messages):
        return "Task analysis complete. No external actions were performed."

    monkeypatch.setattr("agent.runtime.generate_completion", fake_completion)
    created = client.post("/api/tasks", json={"title": "Analyze the architecture"})
    task_id = created.json()["id"]
    response = client.post(f"/api/tasks/{task_id}/run")
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert "No external actions" in response.json()["result"]

def test_manual_task_run_is_blocked_by_global_pause_and_emergency_stop(client):
    created = client.post("/api/tasks", json={"title": "Must remain paused"})
    assert created.status_code == 201
    task_id = created.json()["id"]

    # The fixture starts globally paused.
    blocked_by_pause = client.post(f"/api/tasks/{task_id}/run")
    assert blocked_by_pause.status_code == 409
    assert client.get("/api/tasks").json()[0]["status"] == "pending"

    stopped = client.post("/api/scheduler/emergency-stop")
    assert stopped.status_code == 200

    blocked_by_stop = client.post(f"/api/tasks/{task_id}/run")
    assert blocked_by_stop.status_code == 409
    assert client.get("/api/tasks").json()[0]["status"] == "pending"


def test_scheduler_status_reports_continuous_operation(client):
    response = client.get("/api/scheduler/status")
    assert response.status_code == 200
    status = response.json()
    assert status["continuous_operation"] is True
    assert status["sleep_schedule"] is False
    assert status["worker_limit"] == 1
    assert status["queued"] == 0


def test_mission_create_list_pause_and_resume(client):
    created = client.post(
        "/api/missions",
        json={
            "title": "Test recurring research mission",
            "description": "Test mission only.",
            "department": "Research",
            "priority": "high",
            "recurring_interval_minutes": 60,
        },
    )
    assert created.status_code == 201
    mission = created.json()
    mission_id = mission["id"]
    assert mission["status"] == "queued"
    assert mission["priority"] == "high"
    assert mission["recurring_interval_minutes"] == 60

    listed = client.get("/api/missions")
    assert listed.status_code == 200
    assert any(item["id"] == mission_id for item in listed.json())

    paused = client.post(f"/api/missions/{mission_id}/pause")
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"

    resumed = client.post(f"/api/missions/{mission_id}/resume")
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "queued"


def test_mission_validation_and_missing_mission(client):
    invalid = client.post(
        "/api/missions",
        json={
            "title": "Invalid interval",
            "recurring_interval_minutes": 2,
        },
    )
    assert invalid.status_code == 422

    missing_pause = client.post("/api/missions/999999/pause")
    assert missing_pause.status_code == 404

    missing_resume = client.post("/api/missions/999999/resume")
    assert missing_resume.status_code == 404



def test_scheduler_starts_globally_paused_and_requires_explicit_resume(client):
    status = client.get("/api/scheduler/status")
    assert status.status_code == 200
    assert status.json()["globally_paused"] is True

    paused = client.post("/api/scheduler/pause-all")
    assert paused.status_code == 200
    assert paused.json()["globally_paused"] is True

    resumed = client.post("/api/scheduler/resume-all")
    assert resumed.status_code == 200
    assert resumed.json()["globally_paused"] is False

    paused_again = client.post("/api/scheduler/pause-all")
    assert paused_again.status_code == 200
    assert paused_again.json()["globally_paused"] is True


def test_scheduler_reinitialization_always_restores_global_pause(client):
    from agent.scheduler import (
        initialize_scheduler,
        is_globally_paused,
        set_global_pause,
    )

    set_global_pause(False)
    assert is_globally_paused() is False

    # Every startup must restore the fail-safe pause.
    initialize_scheduler()
    assert is_globally_paused() is True

    # Even if someone resumes later, another initialization pauses again.
    set_global_pause(False)
    assert is_globally_paused() is False

    initialize_scheduler()
    assert is_globally_paused() is True


def test_global_pause_fails_closed_when_setting_is_missing(client):
    from agent.database import get_connection
    from agent.scheduler import is_globally_paused

    with get_connection() as connection:
        connection.execute(
            "DELETE FROM scheduler_state WHERE key = 'global_paused'"
        )

    assert is_globally_paused() is True



def test_emergency_stop_latches_and_requires_explicit_clear(client):
    from agent.scheduler import is_emergency_stopped, is_globally_paused

    initial = client.get("/api/scheduler/status").json()
    assert initial["emergency_stopped"] is False
    assert initial["globally_paused"] is True

    stopped = client.post("/api/scheduler/emergency-stop")
    assert stopped.status_code == 200
    assert stopped.json()["emergency_stopped"] is True
    assert is_emergency_stopped() is True

    blocked = client.post("/api/scheduler/resume-all")
    assert blocked.status_code == 409
    assert is_globally_paused() is True

    cleared = client.post("/api/scheduler/clear-emergency-stop")
    assert cleared.status_code == 200
    assert cleared.json()["emergency_stopped"] is False
    assert cleared.json()["globally_paused"] is True
    assert is_emergency_stopped() is False
    assert is_globally_paused() is True

    resumed = client.post("/api/scheduler/resume-all")
    assert resumed.status_code == 200
    assert resumed.json()["globally_paused"] is False



def test_emergency_stop_cancels_active_manual_task(client, monkeypatch):
    import asyncio
    import threading

    started = threading.Event()
    request_outcome = {}

    async def blocked_prompt(title, description):
        started.set()
        await asyncio.Event().wait()

    monkeypatch.setattr("agent.api.main.execute_task_prompt", blocked_prompt)
    monkeypatch.setattr("agent.api.main.model_is_configured", lambda: True)

    created = client.post(
        "/api/tasks",
        json={"title": "Manual emergency cancellation test"},
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    # The test fixture starts paused; resume only its isolated scheduler.
    resumed = client.post("/api/scheduler/resume-all")
    assert resumed.status_code == 200

    def run_manual_task():
        try:
            request_outcome["response"] = client.post(
                f"/api/tasks/{task_id}/run"
            )
        except BaseException as exc:
            request_outcome["exception"] = exc

    worker = threading.Thread(target=run_manual_task, daemon=True)
    worker.start()

    assert started.wait(10), "Manual task did not reach its AI prompt."

    stopped = client.post("/api/scheduler/emergency-stop")
    assert stopped.status_code == 200
    assert stopped.json()["emergency_stopped"] is True

    worker.join(timeout=10)
    assert not worker.is_alive(), "Manual task request did not stop."

    tasks = client.get("/api/tasks").json()
    task = next(item for item in tasks if item["id"] == task_id)

    print("\\n--- MANUAL CANCELLATION DIAGNOSTICS ---")
    print("Task after emergency stop:", task)
    print("Request outcome:", request_outcome)
    from agent import scheduler
    print("Tracked manual task count:", len(scheduler._active_manual_tasks))
    print("Emergency stop status:", scheduler.scheduler_status())

    assert task["status"] == "paused"
    assert "interrupted" in task["result"].lower()

def test_emergency_stop_cancels_active_mission_and_keeps_runner_alive(
    client, monkeypatch
):
    import asyncio
    import threading
    from agent.database import get_connection

    started = threading.Event()

    async def blocked_prompt(title, description):
        started.set()
        await asyncio.Event().wait()

    monkeypatch.setattr("agent.scheduler.execute_task_prompt", blocked_prompt)
    monkeypatch.setattr("agent.scheduler.model_is_configured", lambda: True)
    monkeypatch.setattr("agent.scheduler.POLL_SECONDS", 0.05)

    created = client.post(
        "/api/missions",
        json={
            "title": "Emergency cancellation test",
            "department": "Testing",
        },
    )
    assert created.status_code == 201
    mission_id = created.json()["id"]

    assert client.post("/api/scheduler/resume-all").status_code == 200
    assert started.wait(10), "Scheduler did not start the test mission."

    stopped = client.post("/api/scheduler/emergency-stop")
    assert stopped.status_code == 200
    assert stopped.json()["emergency_stopped"] is True

    mission = next(
        item for item in client.get("/api/missions").json()
        if item["id"] == mission_id
    )
    assert mission["status"] == "paused"
    assert "interrupted" in mission["last_result"].lower()

    with get_connection() as connection:
        run = connection.execute(
            "SELECT status, completed_at FROM mission_runs WHERE mission_id = ?",
            (mission_id,),
        ).fetchone()

    assert run is not None
    assert run["status"] == "cancelled"
    assert run["completed_at"] is not None

    status = client.get("/api/scheduler/status").json()
    assert status["emergency_stopped"] is True
    assert status["globally_paused"] is True
    assert status["current_mission_id"] is None
    assert status["running"] is True


def test_api_requires_founder_session(client):
    client.cookies.delete("agent_founder_session")
    response = client.get("/api/tasks")
    assert response.status_code == 401
    clear_stop = client.post("/api/scheduler/clear-emergency-stop")
    assert clear_stop.status_code == 401


def test_founder_login_rejects_wrong_password(client):
    client.post("/api/auth/logout")
    response = client.post(
        "/api/auth/login",
        json={"password": "not-the-founder-password"},
    )
    assert response.status_code == 401


def test_founder_logout_clears_session(client):
    response = client.post("/api/auth/logout")
    assert response.status_code == 200
    protected = client.get("/api/tasks")
    assert protected.status_code == 401



def test_approval_workflow_records_decision_without_execution(client):
    from agent.approvals import create_approval_request

    created = create_approval_request(
        action_type="external_message",
        title="Test message approval",
        description="Test-only request; no message will be sent.",
        payload={"recipient": "test@example.invalid", "message": "Test only"},
    )
    approval_id = created["id"]
    assert created["status"] == "pending"
    assert created["payload_integrity_valid"] is True

    listed = client.get("/api/approvals?status=pending")
    assert listed.status_code == 200
    assert any(item["id"] == approval_id for item in listed.json())

    decision = client.post(
        f"/api/approvals/{approval_id}/decision",
        json={"decision": "approved", "decision_note": "Workflow test only."},
    )
    assert decision.status_code == 200
    assert decision.json()["status"] == "approved"
    assert decision.json()["decided_by"] == "founder"

    events = client.get(f"/api/approvals/{approval_id}/events")
    assert events.status_code == 200
    assert [event["event_type"] for event in events.json()] == ["requested", "approved"]

    repeated = client.post(
        f"/api/approvals/{approval_id}/decision",
        json={"decision": "rejected"},
    )
    assert repeated.status_code == 409


def test_approval_payload_tampering_blocks_decision(client):
    from agent.approvals import create_approval_request
    from agent.database import get_connection

    created = create_approval_request(
        action_type="purchase",
        title="Tamper detection test",
        description="Test-only payload integrity check.",
        payload={"item": "test item", "amount": 1},
    )
    approval_id = created["id"]

    with get_connection() as connection:
        connection.execute(
            "UPDATE approval_requests SET payload_json = ? WHERE id = ?",
            ('{"amount":999,"item":"changed"}', approval_id),
        )

    detail = client.get(f"/api/approvals/{approval_id}")
    assert detail.status_code == 200
    assert detail.json()["payload_integrity_valid"] is False

    decision = client.post(
        f"/api/approvals/{approval_id}/decision",
        json={"decision": "approved"},
    )
    assert decision.status_code == 409

def test_all_approval_routes_require_founder_session(client):
    from agent.approvals import create_approval_request

    created = create_approval_request(
        action_type="external_message",
        title="Authentication boundary test",
        description="Test-only request; no message will be sent.",
        payload={"recipient": "test@example.invalid"},
    )
    approval_id = created["id"]

    client.cookies.delete("agent_founder_session")

    responses = [
        client.get("/api/approvals"),
        client.get(f"/api/approvals/{approval_id}"),
        client.get(f"/api/approvals/{approval_id}/events"),
        client.post(
            f"/api/approvals/{approval_id}/decision",
            json={"decision": "approved"},
        ),
    ]

    assert [response.status_code for response in responses] == [
        401, 401, 401, 401
    ]


def test_approval_decision_rejects_untrusted_origin(client):
    from agent.approvals import create_approval_request, get_approval_request

    created = create_approval_request(
        action_type="external_message",
        title="Origin protection test",
        description="Test-only request; no message will be sent.",
        payload={"recipient": "test@example.invalid"},
    )
    approval_id = created["id"]

    response = client.post(
        f"/api/approvals/{approval_id}/decision",
        json={"decision": "approved"},
        headers={"Origin": "https://untrusted.example"},
    )

    assert response.status_code == 403

    unchanged = get_approval_request(approval_id)
    assert unchanged["status"] == "pending"
    assert unchanged["decided_at"] is None


def _create_test_sms_contact(client, name):
    response = client.post(
        "/api/contacts",
        json={
            "name": name,
            "methods": [
                {
                    "method_type": "phone",
                    "value": "+15555550123",
                    "is_primary": True,
                }
            ],
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def _create_consented_sms_draft(client, name):
    contact_id = _create_test_sms_contact(client, name)
    consent = client.put(
        f"/api/communications/consent/{contact_id}",
        json={"consent_status": "opted_in"},
    )
    assert consent.status_code == 200

    draft = client.post(
        "/api/communications/drafts",
        json={"contact_id": contact_id, "body": "Test-only message."},
    )
    assert draft.status_code == 201
    assert draft.json()["status"] == "pending_founder_approval"
    return contact_id, draft.json()["id"]


def test_sms_approval_blocked_after_consent_changes_to_unknown(client):
    contact_id, draft_id = _create_consented_sms_draft(client, "Consent Unknown Test")

    changed = client.put(
        f"/api/communications/consent/{contact_id}",
        json={"consent_status": "unknown"},
    )
    assert changed.status_code == 200

    decision = client.post(
        f"/api/communications/drafts/{draft_id}/decision",
        json={"decision": "approve"},
    )
    assert decision.status_code == 409
    assert "consent" in decision.json()["detail"].lower()


def test_sms_opt_out_cancels_pending_draft(client):
    contact_id, draft_id = _create_consented_sms_draft(client, "Consent Opt Out Test")

    changed = client.put(
        f"/api/communications/consent/{contact_id}",
        json={"consent_status": "opted_out"},
    )
    assert changed.status_code == 200

    drafts = client.get("/api/communications/drafts?status=cancelled")
    assert drafts.status_code == 200
    assert any(item["id"] == draft_id for item in drafts.json())

    decision = client.post(
        f"/api/communications/drafts/{draft_id}/decision",
        json={"decision": "approve"},
    )
    assert decision.status_code == 409


def test_opted_in_sms_approval_is_recorded_but_not_sent(client):
    _, draft_id = _create_consented_sms_draft(client, "Consent Approved Test")

    decision = client.post(
        f"/api/communications/drafts/{draft_id}/decision",
        json={"decision": "approve", "note": "Founder test approval"},
    )
    assert decision.status_code == 200
    assert decision.json()["status"] == "approved_awaiting_provider"
    assert decision.json()["delivery"] == "NOT_SENT"


def test_gmail_integration_is_disconnected_and_delivery_disabled_by_default(client):
    response = client.get("/api/integrations/gmail/status")
    assert response.status_code == 200
    status = response.json()
    assert status["connected"] is False
    assert status["delivery_enabled"] is False


def test_gmail_routes_require_founder_session(client):
    client.cookies.delete("agent_founder_session")
    assert client.get("/api/integrations/gmail/status").status_code == 401
    assert client.get("/api/integrations/gmail/messages").status_code == 401
    assert client.post("/api/integrations/gmail/connect").status_code == 401


def test_gmail_label_action_rejects_unapproved_actions(client):
    response = client.post(
        "/api/integrations/gmail/messages/example-id/action",
        json={"action": "delete"},
    )
    assert response.status_code == 422


def test_gmail_test_sender_rejects_account_mismatch_before_network_call(client, monkeypatch):
    from agent.gmail_integration import initialize_gmail_schema
    from agent.database import get_connection

    monkeypatch.setattr(settings, "gmail_founder_email", "founder@example.com")
    initialize_gmail_schema()
    with get_connection() as connection:
        connection.execute(
            "UPDATE gmail_integration SET connected_email = ? WHERE id = 1",
            ("different@example.com",),
        )
    response = client.post(
        "/api/integrations/gmail/send-founder-test",
        json={"subject": "Test", "body": "Test only"},
    )
    assert response.status_code == 403
