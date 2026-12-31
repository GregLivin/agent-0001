"""Persistent founder approval request service.

This module stores requests and decisions. It does not execute approved
actions and does not expose an HTTP endpoint.
"""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from agent.database import get_connection


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(value: datetime | None = None) -> str:
    return (value or _now()).isoformat()


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def _event(
    connection,
    approval_id: int,
    event_type: str,
    actor: str,
    details: dict | None = None,
) -> None:
    connection.execute("""
        INSERT INTO approval_events (
            approval_id, event_type, actor, details_json, created_at
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        approval_id,
        event_type,
        actor,
        _canonical_json(details or {}),
        _stamp(),
    ))


def _expire_if_needed(connection, row) -> bool:
    if row is None or row["status"] != "pending":
        return False

    expires_at = datetime.fromisoformat(row["expires_at"])
    if _now() < expires_at:
        return False

    connection.execute("""
        UPDATE approval_requests
        SET status = 'expired'
        WHERE id = ? AND status = 'pending'
    """, (row["id"],))

    _event(
        connection,
        row["id"],
        "expired",
        "system",
        {"reason": "Approval request expired before a decision."},
    )
    return True


def _serialize(row) -> dict | None:
    if row is None:
        return None

    result = dict(row)
    payload_json = result.pop("payload_json")
    result["payload"] = json.loads(payload_json)
    actual_hash = hashlib.sha256(payload_json.encode("utf-8")).hexdigest()
    result["payload_integrity_valid"] = (
        actual_hash == result["payload_sha256"]
    )
    return result


def create_approval_request(
    action_type: str,
    title: str,
    description: str,
    payload: dict,
    requested_by: str = "buddy",
    expires_in_hours: int = 24,
) -> dict:
    action_type = action_type.strip()
    title = title.strip()
    requested_by = requested_by.strip()

    if not action_type or len(action_type) > 100:
        raise ValueError("action_type must contain 1-100 characters.")
    if not title or len(title) > 250:
        raise ValueError("title must contain 1-250 characters.")
    if not requested_by:
        raise ValueError("requested_by cannot be empty.")
    if not isinstance(payload, dict):
        raise ValueError("payload must be a dictionary.")
    if not isinstance(expires_in_hours, int) or not 1 <= expires_in_hours <= 720:
        raise ValueError("expires_in_hours must be between 1 and 720.")

    payload_json = _canonical_json(payload)
    payload_hash = hashlib.sha256(
        payload_json.encode("utf-8")
    ).hexdigest()

    requested_at = _now()
    expires_at = requested_at + timedelta(hours=expires_in_hours)

    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO approval_requests (
                action_type, title, description,
                payload_json, payload_sha256,
                status, requested_by, requested_at, expires_at
            )
            VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)
        """, (
            action_type,
            title,
            description.strip(),
            payload_json,
            payload_hash,
            requested_by,
            _stamp(requested_at),
            _stamp(expires_at),
        ))

        approval_id = cursor.lastrowid

        _event(
            connection,
            approval_id,
            "requested",
            requested_by,
            {
                "action_type": action_type,
                "payload_sha256": payload_hash,
            },
        )

        row = connection.execute(
            "SELECT * FROM approval_requests WHERE id = ?",
            (approval_id,),
        ).fetchone()

        return _serialize(row)


def get_approval_request(approval_id: int) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM approval_requests WHERE id = ?",
            (approval_id,),
        ).fetchone()

        _expire_if_needed(connection, row)

        row = connection.execute(
            "SELECT * FROM approval_requests WHERE id = ?",
            (approval_id,),
        ).fetchone()

        return _serialize(row)


def list_approval_requests(
    status: str | None = None,
    limit: int = 100,
) -> list[dict]:
    safe_limit = max(1, min(int(limit), 500))

    if status is not None and status not in {
        "pending", "approved", "rejected", "expired"
    }:
        raise ValueError("Invalid approval status.")

    with get_connection() as connection:
        pending = connection.execute("""
            SELECT * FROM approval_requests
            WHERE status = 'pending'
        """).fetchall()

        for row in pending:
            _expire_if_needed(connection, row)

        if status is None:
            rows = connection.execute("""
                SELECT * FROM approval_requests
                ORDER BY id DESC LIMIT ?
            """, (safe_limit,)).fetchall()
        else:
            rows = connection.execute("""
                SELECT * FROM approval_requests
                WHERE status = ?
                ORDER BY id DESC LIMIT ?
            """, (status, safe_limit)).fetchall()

        return [_serialize(row) for row in rows]


def decide_approval_request(
    approval_id: int,
    decision: str,
    decided_by: str,
    decision_note: str = "",
) -> dict:
    decision = decision.strip().lower()
    decided_by = decided_by.strip().lower()

    if decision not in {"approved", "rejected"}:
        raise ValueError("Decision must be approved or rejected.")

    # The eventual API must derive this identity from the authenticated
    # founder session, never from an untrusted request body.
    if decided_by != "founder":
        raise PermissionError("Only the authenticated founder may decide.")

    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM approval_requests WHERE id = ?",
            (approval_id,),
        ).fetchone()

        if row is None:
            raise ValueError("Approval request was not found.")

        _expire_if_needed(connection, row)

        row = connection.execute(
            "SELECT * FROM approval_requests WHERE id = ?",
            (approval_id,),
        ).fetchone()

        if row["status"] == "expired":
            return _serialize(row)

        serialized = _serialize(row)
        if not serialized["payload_integrity_valid"]:
            raise ValueError("Approval payload integrity check failed.")


        if row["status"] != "pending":
            raise ValueError(
                f"Request is already {row['status']}; decisions are final."
            )

        decided_at = _stamp()

        cursor = connection.execute("""
            UPDATE approval_requests
            SET status = ?, decided_at = ?,
                decided_by = ?, decision_note = ?
            WHERE id = ? AND status = 'pending'
        """, (
            decision,
            decided_at,
            decided_by,
            decision_note.strip(),
            approval_id,
        ))
        if cursor.rowcount != 1:
            raise ValueError("Approval request changed before the decision was recorded.")

        _event(
            connection,
            approval_id,
            decision,
            decided_by,
            {"decision_note": decision_note.strip()},
        )

        updated = connection.execute(
            "SELECT * FROM approval_requests WHERE id = ?",
            (approval_id,),
        ).fetchone()

        return _serialize(updated)


def list_approval_events(approval_id: int) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT * FROM approval_events
            WHERE approval_id = ?
            ORDER BY id ASC
        """, (approval_id,)).fetchall()

        result = []
        for row in rows:
            item = dict(row)
            item["details"] = json.loads(item.pop("details_json"))
            result.append(item)

        return result
