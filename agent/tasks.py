from typing import Any
from fastapi import HTTPException
from agent.database import get_connection
from agent.activity import record_activity

VALID_STATUSES = {"pending", "in_progress", "paused", "completed", "failed"}
VALID_PRIORITIES = {"low", "normal", "high", "urgent"}


def list_tasks() -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM tasks ORDER BY created_at DESC, id DESC").fetchall()
        return [dict(row) for row in rows]


def get_task(task_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row) if row else None


def create_task(title: str, description: str = "", priority: str = "normal") -> dict[str, Any]:
    clean_title = title.strip()
    if not clean_title:
        raise HTTPException(status_code=422, detail="Task title cannot be empty")
    if priority not in VALID_PRIORITIES:
        raise HTTPException(status_code=422, detail="Invalid task priority")
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO tasks (title, description, priority) VALUES (?, ?, ?)",
            (clean_title, description, priority),
        )
        row = connection.execute("SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)).fetchone()
        task = dict(row)
    record_activity("task_created", f"Task created: {clean_title}", {"task_id": task["id"], "priority": priority})
    return task


def update_task_status(task_id: int, status: str, result: str | None = None) -> dict[str, Any]:
    if status not in VALID_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid task status")
    with get_connection() as connection:
        if status == "in_progress":
            cursor = connection.execute(
                "UPDATE tasks SET status = ?, started_at = COALESCE(started_at, CURRENT_TIMESTAMP), updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, task_id),
            )
        elif status in {"completed", "failed"}:
            cursor = connection.execute(
                "UPDATE tasks SET status = ?, result = COALESCE(?, result), completed_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, result, task_id),
            )
        elif result is not None:
            cursor = connection.execute(
                "UPDATE tasks SET status = ?, result = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, result, task_id),
            )
        else:
            cursor = connection.execute(
                "UPDATE tasks SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, task_id),
            )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Task not found")
        row = connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        task = dict(row)
    record_activity(
        "task_updated", f"Task status changed to {status}: {task['title']}",
        {"task_id": task_id, "status": status},
    )
    return task
