import json
from typing import Any
from agent.database import get_connection


def record_activity(event_type: str, message: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = json.dumps(details or {})
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO activity (event_type, message, details) VALUES (?, ?, ?)",
            (event_type, message, payload),
        )
        row = connection.execute("SELECT * FROM activity WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)
