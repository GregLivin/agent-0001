"""Small, auditable persistent-memory store backed by SQLite."""
from typing import Any
from agent.database import get_connection
from agent.activity import record_activity


def create_memory(
    content: str,
    category: str = "general",
    source: str = "founder",
    verification_status: str = "unverified",
    confidence: float = 0.5,
    source_uri: str = "",
) -> dict[str, Any]:
    clean_content = content.strip()
    if not clean_content:
        raise ValueError("Memory content cannot be empty.")
    if verification_status not in {"verified", "unverified", "assumption", "plan"}:
        raise ValueError("Invalid memory verification status.")
    if not 0 <= confidence <= 1:
        raise ValueError("Memory confidence must be between 0 and 1.")
    with get_connection() as connection:
        cursor = connection.execute(
            """INSERT INTO memories
               (content, category, source, verification_status, confidence, source_uri)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (clean_content, category, source, verification_status, confidence, source_uri),
        )
        row = connection.execute("SELECT * FROM memories WHERE id = ?", (cursor.lastrowid,)).fetchone()
        memory = dict(row)
    record_activity("memory_saved", "A memory was saved to Agent-0001's persistent memory.", {
        "memory_id": memory["id"], "category": category,
        "verification_status": verification_status, "confidence": confidence,
    })
    return memory


def list_memories(query: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    safe_limit = max(1, min(limit, 500))
    with get_connection() as connection:
        if query and query.strip():
            pattern = f"%{query.strip()}%"
            rows = connection.execute(
                "SELECT * FROM memories WHERE is_active = 1 AND content LIKE ? ORDER BY id DESC LIMIT ?",
                (pattern, safe_limit),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM memories WHERE is_active = 1 ORDER BY id DESC LIMIT ?",
                (safe_limit,),
            ).fetchall()
        return [dict(row) for row in rows]


def deactivate_memory(memory_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            "UPDATE memories SET is_active = 0, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND is_active = 1",
            (memory_id,),
        )
        changed = cursor.rowcount > 0
    if changed:
        record_activity("memory_deactivated", "A memory was deactivated.", {"memory_id": memory_id})
    return changed
