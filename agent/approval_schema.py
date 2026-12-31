"""Persistent database schema for founder approval requests."""
import sqlite3


def initialize_approval_schema(connection: sqlite3.Connection) -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS approval_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action_type TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            payload_json TEXT NOT NULL,
            payload_sha256 TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN (
                    'pending', 'approved', 'rejected', 'expired'
                )),
            requested_by TEXT NOT NULL DEFAULT 'buddy',
            requested_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            decided_at TEXT,
            decided_by TEXT,
            decision_note TEXT NOT NULL DEFAULT ''
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_approval_requests_status
        ON approval_requests(status, requested_at)
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS approval_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            approval_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            actor TEXT NOT NULL,
            details_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY(approval_id)
                REFERENCES approval_requests(id) ON DELETE CASCADE
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_approval_events_request
        ON approval_events(approval_id, id)
    """)
