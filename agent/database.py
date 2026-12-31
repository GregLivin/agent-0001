"""SQLite persistence with additive migrations for existing installations."""
import re
import sqlite3
from contextlib import contextmanager
from typing import Iterator

from agent.config import settings


def _add_missing_columns(connection: sqlite3.Connection, table: str, columns: dict[str, str]) -> None:
    existing = {row[1] for row in connection.execute(f"PRAGMA table_info({table})").fetchall()}
    for name, definition in columns.items():
        if name not in existing:
            connection.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")



def _migrate_tasks_paused_status(connection: sqlite3.Connection) -> None:
    """Rebuild the tasks table when its CHECK constraint predates paused."""
    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'tasks'"
    ).fetchone()
    if not row or not row[0]:
        return

    schema = row[0]
    old_check = "CHECK(status IN ('pending', 'in_progress', 'completed', 'failed'))"
    new_check = "CHECK(status IN ('pending', 'in_progress', 'paused', 'completed', 'failed'))"

    normalized_schema = " ".join(schema.split()).lower()
    normalized_old_check = " ".join(old_check.split()).lower()
    normalized_new_check = " ".join(new_check.split()).lower()

    if normalized_new_check in normalized_schema:
        return

    # Older additive-migration databases may have no status CHECK at all.
    # In that case, preserve the existing table and its status definition.
    has_status_check = re.search(
        r"CHECK\s*\(\s*status\b",
        schema,
        flags=re.IGNORECASE,
    )
    if not has_status_check:
        return

    if normalized_old_check not in normalized_schema:
        raise RuntimeError(
            "The tasks table has an unexpected status constraint; "
            "refusing to alter it automatically."
        )
    if "CREATE TABLE tasks" not in schema:
        raise RuntimeError("Unexpected tasks table definition; migration stopped.")

    saved_objects = connection.execute(
        """
        SELECT sql FROM sqlite_master
        WHERE tbl_name = 'tasks'
          AND type IN ('index', 'trigger')
          AND sql IS NOT NULL
        """
    ).fetchall()

    columns = [
        row[1] for row in connection.execute("PRAGMA table_info(tasks)").fetchall()
    ]
    if not columns:
        raise RuntimeError("Could not read tasks table columns; migration stopped.")

    connection.execute("DROP TABLE IF EXISTS tasks_new")
    new_schema = schema.replace("CREATE TABLE tasks", "CREATE TABLE tasks_new", 1)
    new_schema = new_schema.replace(old_check, new_check, 1)
    connection.execute(new_schema)

    column_sql = ", ".join(f'"{name}"' for name in columns)
    connection.execute(
        f"INSERT INTO tasks_new ({column_sql}) "
        f"SELECT {column_sql} FROM tasks"
    )

    connection.execute("DROP TABLE tasks")
    connection.execute("ALTER TABLE tasks_new RENAME TO tasks")

    for saved in saved_objects:
        connection.execute(saved[0])


def initialize_database() -> None:
    from agent.approval_schema import initialize_approval_schema
    settings.agent_data_dir.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(settings.database_path) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending', 'in_progress', 'completed', 'failed')),
                priority TEXT NOT NULL DEFAULT 'normal'
                    CHECK(priority IN ('low', 'normal', 'high', 'urgent')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        _add_missing_columns(connection, "tasks", {
            "result": "TEXT NOT NULL DEFAULT ''",
            "started_at": "TEXT",
            "completed_at": "TEXT",
        })
        _migrate_tasks_paused_status(connection)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                message TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL DEFAULT 'New conversation',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'general',
                source TEXT NOT NULL DEFAULT 'founder',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_memories_active ON memories(is_active, id)")

        _add_missing_columns(connection, "memories", {
            "verification_status": "TEXT NOT NULL DEFAULT 'unverified'",
            "confidence": "REAL NOT NULL DEFAULT 0.5",
            "source_uri": "TEXT NOT NULL DEFAULT ''",
        })
        connection.execute("CREATE INDEX IF NOT EXISTS idx_memories_verification ON memories(verification_status, id DESC)")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                contact_type TEXT NOT NULL DEFAULT 'person',
                company TEXT NOT NULL DEFAULT '',
                job_title TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT 'general',
                notes TEXT NOT NULL DEFAULT '',
                preferred_contact TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'founder',
                email_search TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS contact_methods (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contact_id INTEGER NOT NULL,
                method_type TEXT NOT NULL,
                value TEXT NOT NULL,
                label TEXT NOT NULL DEFAULT '',
                is_primary INTEGER NOT NULL DEFAULT 0,
                source TEXT NOT NULL DEFAULT 'founder',
                verified_at TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(contact_id) REFERENCES contacts(id) ON DELETE CASCADE
            )
        """)

        connection.execute("CREATE INDEX IF NOT EXISTS idx_contacts_name ON contacts(name)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_contact_methods_contact ON contact_methods(contact_id)")
        initialize_approval_schema(connection)

        connection.commit()


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    settings.agent_data_dir.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(settings.database_path, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 15000")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
