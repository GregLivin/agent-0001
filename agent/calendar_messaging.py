from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent.database import get_connection
from agent.activity import record_activity

router = APIRouter(tags=["Calendar and Communications"])


def now():
    return datetime.now(timezone.utc).isoformat()


def initialize_calendar_messaging():
    with get_connection() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS calendar_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            location TEXT NOT NULL DEFAULT '',
            starts_at TEXT NOT NULL,
            ends_at TEXT NOT NULL,
            timezone TEXT NOT NULL DEFAULT 'America/Chicago',
            event_type TEXT NOT NULL DEFAULT 'appointment',
            recurrence_json TEXT NOT NULL DEFAULT '{}',
            reminder_minutes INTEGER NOT NULL DEFAULT 15,
            status TEXT NOT NULL DEFAULT 'scheduled',
            external_sync_status TEXT NOT NULL DEFAULT 'local_only',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_calendar_start
        ON calendar_events(starts_at);

        CREATE TABLE IF NOT EXISTS communication_consents (
            contact_id INTEGER PRIMARY KEY,
            consent_status TEXT NOT NULL DEFAULT 'unknown'
                CHECK(consent_status IN ('unknown','opted_in','opted_out')),
            consent_source TEXT NOT NULL DEFAULT '',
            consent_recorded_at TEXT,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS communication_drafts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contact_id INTEGER NOT NULL,
            recipient TEXT NOT NULL,
            channel TEXT NOT NULL DEFAULT 'sms',
            body TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'awaiting_consent'
                CHECK(status IN (
                    'awaiting_consent',
                    'pending_founder_approval',
                    'approved_awaiting_provider',
                    'rejected',
                    'cancelled'
                )),
            approval_note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_communication_drafts
        ON communication_drafts(status, id DESC);
        """)


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=10000)
    location: str = Field(default="", max_length=500)
    starts_at: str = Field(min_length=10, max_length=80)
    ends_at: str = Field(min_length=10, max_length=80)
    timezone: str = Field(default="America/Chicago", max_length=80)
    event_type: Literal[
        "appointment", "meeting", "deadline", "bill",
        "birthday", "project", "reminder", "personal"
    ] = "appointment"
    recurrence: dict = Field(default_factory=dict)
    reminder_minutes: int = Field(default=15, ge=0, le=10080)


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    location: str | None = Field(default=None, max_length=500)
    starts_at: str | None = Field(default=None, max_length=80)
    ends_at: str | None = Field(default=None, max_length=80)
    timezone: str | None = Field(default=None, max_length=80)
    event_type: Literal[
        "appointment", "meeting", "deadline", "bill",
        "birthday", "project", "reminder", "personal"
    ] | None = None
    recurrence: dict | None = None
    reminder_minutes: int | None = Field(default=None, ge=0, le=10080)
    status: Literal["scheduled", "completed", "cancelled"] | None = None


class ConsentUpdate(BaseModel):
    consent_status: Literal["opted_in", "opted_out", "unknown"]
    consent_source: str = Field(default="founder_recorded", max_length=200)


class MessageDraftCreate(BaseModel):
    contact_id: int
    body: str = Field(min_length=1, max_length=5000)


class MessageDecision(BaseModel):
    decision: Literal["approve", "reject", "cancel"]
    note: str = Field(default="", max_length=1000)


def _parse_time(value):
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        raise HTTPException(422, "Use a valid ISO-8601 date/time.")


@router.get("/api/calendar/events")
def list_calendar_events(
    start: str | None = None,
    end: str | None = None,
    limit: int = 300
):
    limit = max(1, min(limit, 1000))
    clauses = []
    args = []

    if start:
        clauses.append("starts_at >= ?")
        args.append(start)
    if end:
        clauses.append("starts_at <= ?")
        args.append(end)

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    with get_connection() as db:
        rows = db.execute(
            f"SELECT * FROM calendar_events {where} "
            "ORDER BY starts_at LIMIT ?",
            (*args, limit)
        ).fetchall()

    result = []
    for row in rows:
        item = dict(row)
        item["recurrence"] = json.loads(item.pop("recurrence_json"))
        result.append(item)
    return result


@router.post("/api/calendar/events", status_code=201)
def create_calendar_event(payload: EventCreate):
    start = _parse_time(payload.starts_at)
    end = _parse_time(payload.ends_at)

    if end <= start:
        raise HTTPException(422, "Event end must be after its start.")

    timestamp = now()
    with get_connection() as db:
        cur = db.execute(
            """INSERT INTO calendar_events
            (title, description, location, starts_at, ends_at, timezone,
             event_type, recurrence_json, reminder_minutes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                payload.title, payload.description, payload.location,
                payload.starts_at, payload.ends_at, payload.timezone,
                payload.event_type, json.dumps(payload.recurrence),
                payload.reminder_minutes, timestamp, timestamp
            )
        )
        item = dict(db.execute(
            "SELECT * FROM calendar_events WHERE id=?",
            (cur.lastrowid,)
        ).fetchone())

    item["recurrence"] = json.loads(item.pop("recurrence_json"))
    record_activity("calendar_event_created", payload.title, {"event_id": item["id"]})
    return item


@router.patch("/api/calendar/events/{event_id}")
def update_calendar_event(event_id: int, payload: EventUpdate):
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(400, "No event changes supplied.")

    with get_connection() as db:
        row = db.execute(
            "SELECT * FROM calendar_events WHERE id=?", (event_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(404, "Calendar event not found.")

        current = dict(row)
        current["recurrence"] = json.loads(current.pop("recurrence_json"))
        merged = {**current, **updates}

        start = _parse_time(merged["starts_at"])
        end = _parse_time(merged["ends_at"])
        if end <= start:
            raise HTTPException(422, "Event end must be after its start.")

        db.execute(
            """UPDATE calendar_events SET
            title=?, description=?, location=?, starts_at=?, ends_at=?,
            timezone=?, event_type=?, recurrence_json=?, reminder_minutes=?,
            status=?, updated_at=? WHERE id=?""",
            (
                merged["title"], merged["description"], merged["location"],
                merged["starts_at"], merged["ends_at"], merged["timezone"],
                merged["event_type"], json.dumps(merged["recurrence"]),
                merged["reminder_minutes"], merged["status"], now(), event_id
            )
        )
        item = dict(db.execute(
            "SELECT * FROM calendar_events WHERE id=?", (event_id,)
        ).fetchone())

    item["recurrence"] = json.loads(item.pop("recurrence_json"))
    record_activity("calendar_event_updated", item["title"], {"event_id": event_id})
    return item


@router.delete("/api/calendar/events/{event_id}")
def delete_calendar_event(event_id: int):
    with get_connection() as db:
        row = db.execute(
            "SELECT title FROM calendar_events WHERE id=?", (event_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(404, "Calendar event not found.")
        db.execute("DELETE FROM calendar_events WHERE id=?", (event_id,))

    record_activity("calendar_event_deleted", row["title"], {"event_id": event_id})
    return {"deleted": True, "event_id": event_id}


@router.get("/api/communications/consent")
def list_communication_consent():
    with get_connection() as db:
        rows = db.execute("""
            SELECT c.id AS contact_id, c.name,
                   COALESCE(x.consent_status, 'unknown') AS consent_status,
                   COALESCE(x.consent_source, '') AS consent_source,
                   x.consent_recorded_at
            FROM contacts c
            LEFT JOIN communication_consents x ON x.contact_id=c.id
            ORDER BY c.name
        """).fetchall()
    return [dict(row) for row in rows]


@router.put("/api/communications/consent/{contact_id}")
def update_communication_consent(contact_id: int, payload: ConsentUpdate):
    timestamp = now()
    with get_connection() as db:
        contact = db.execute(
            "SELECT id, name FROM contacts WHERE id=?", (contact_id,)
        ).fetchone()
        if contact is None:
            raise HTTPException(404, "Contact not found.")

        db.execute("""
            INSERT INTO communication_consents
            (contact_id, consent_status, consent_source, consent_recorded_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(contact_id) DO UPDATE SET
                consent_status=excluded.consent_status,
                consent_source=excluded.consent_source,
                consent_recorded_at=excluded.consent_recorded_at,
                updated_at=excluded.updated_at
        """, (
            contact_id, payload.consent_status, payload.consent_source,
            timestamp, timestamp
        ))

        if payload.consent_status == "opted_out":
            db.execute("""
                UPDATE communication_drafts
                SET status='cancelled', updated_at=?
                WHERE contact_id=?
                  AND status IN ('awaiting_consent','pending_founder_approval',
                                 'approved_awaiting_provider')
            """, (timestamp, contact_id))

    record_activity(
        "communication_consent_updated",
        contact["name"],
        {"contact_id": contact_id, "consent_status": payload.consent_status}
    )
    return {
        "contact_id": contact_id,
        "consent_status": payload.consent_status,
        "recorded_at": timestamp
    }


@router.get("/api/communications/drafts")
def list_communication_drafts(status: str | None = None, limit: int = 200):
    limit = max(1, min(limit, 500))
    allowed = {
        "awaiting_consent", "pending_founder_approval",
        "approved_awaiting_provider", "rejected", "cancelled"
    }
    if status and status not in allowed:
        raise HTTPException(422, "Invalid draft status.")

    with get_connection() as db:
        rows = db.execute("""
            SELECT d.*, c.name AS contact_name
            FROM communication_drafts d
            JOIN contacts c ON c.id=d.contact_id
            WHERE (? IS NULL OR d.status=?)
            ORDER BY d.id DESC LIMIT ?
        """, (status, status, limit)).fetchall()
    return [dict(row) for row in rows]


@router.post("/api/communications/drafts", status_code=201)
def create_communication_draft(payload: MessageDraftCreate):
    timestamp = now()

    with get_connection() as db:
        contact = db.execute(
            "SELECT * FROM contacts WHERE id=?", (payload.contact_id,)
        ).fetchone()
        if contact is None:
            raise HTTPException(404, "Contact not found.")

        phone = db.execute("""
            SELECT value FROM contact_methods
            WHERE contact_id=? AND method_type='phone'
            ORDER BY is_primary DESC, id ASC LIMIT 1
        """, (payload.contact_id,)).fetchone()

        if phone is None:
            raise HTTPException(422, "This contact has no saved phone number.")

        consent = db.execute(
            "SELECT consent_status FROM communication_consents WHERE contact_id=?",
            (payload.contact_id,)
        ).fetchone()

        consent_status = consent["consent_status"] if consent else "unknown"
        if consent_status == "opted_out":
            raise HTTPException(403, "This contact has opted out of messages.")

        draft_status = (
            "pending_founder_approval"
            if consent_status == "opted_in"
            else "awaiting_consent"
        )

        cur = db.execute("""
            INSERT INTO communication_drafts
            (contact_id, recipient, channel, body, status, created_at, updated_at)
            VALUES (?, ?, 'sms', ?, ?, ?, ?)
        """, (
            payload.contact_id, phone["value"], payload.body,
            draft_status, timestamp, timestamp
        ))

        item = dict(db.execute(
            "SELECT * FROM communication_drafts WHERE id=?",
            (cur.lastrowid,)
        ).fetchone())

    record_activity(
        "sms_draft_created",
        contact["name"],
        {"draft_id": item["id"], "status": draft_status}
    )
    return item


@router.post("/api/communications/drafts/{draft_id}/decision")
def decide_communication_draft(draft_id: int, payload: MessageDecision):
    timestamp = now()

    with get_connection() as db:
        draft = db.execute(
            "SELECT * FROM communication_drafts WHERE id=?", (draft_id,)
        ).fetchone()
        if draft is None:
            raise HTTPException(404, "Draft not found.")

        if payload.decision == "approve":
            if draft["status"] != "pending_founder_approval":
                raise HTTPException(
                    409, "Only consented drafts awaiting approval can be approved."
                )

            consent = db.execute(
                "SELECT consent_status FROM communication_consents WHERE contact_id=?",
                (draft["contact_id"],)
            ).fetchone()
            consent_status = consent["consent_status"] if consent else "unknown"

            if consent_status != "opted_in":
                raise HTTPException(
                    409,
                    "Approval blocked: the contact's current messaging consent is not opted in."
                )

            status = "approved_awaiting_provider"
        elif payload.decision == "reject":
            if draft["status"] not in (
                "pending_founder_approval", "awaiting_consent"
            ):
                raise HTTPException(409, "This draft cannot be rejected.")
            status = "rejected"
        else:
            if draft["status"] in ("rejected", "cancelled"):
                raise HTTPException(409, "Draft is already closed.")
            status = "cancelled"

        db.execute("""
            UPDATE communication_drafts
            SET status=?, approval_note=?, updated_at=?
            WHERE id=?
        """, (status, payload.note, timestamp, draft_id))

        item = dict(db.execute(
            "SELECT * FROM communication_drafts WHERE id=?", (draft_id,)
        ).fetchone())

    record_activity(
        "sms_draft_" + payload.decision,
        "SMS draft approval decision recorded",
        {"draft_id": draft_id, "status": status}
    )
    return {
        **item,
        "delivery": "NOT_SENT",
        "notice": "No SMS provider is connected. Approval does not send a message."
    }
