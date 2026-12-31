import sqlite3

from agent.database import _migrate_tasks_paused_status


def test_tasks_migration_adds_paused_without_losing_existing_records(tmp_path):
    database = tmp_path / "legacy_tasks.sqlite3"
    connection = sqlite3.connect(database)

    connection.execute("""
        CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending', 'in_progress', 'completed', 'failed')),
            priority TEXT NOT NULL DEFAULT 'normal'
                CHECK(priority IN ('low', 'normal', 'high', 'urgent')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            result TEXT NOT NULL DEFAULT '',
            started_at TEXT,
            completed_at TEXT
        )
    """)
    connection.execute(
        "CREATE INDEX idx_tasks_title_test ON tasks(title)"
    )
    connection.execute(
        """
        INSERT INTO tasks (title, status, result)
        VALUES (?, ?, ?)
        """,
        ("Preserve this task", "in_progress", "Existing task data"),
    )
    connection.commit()

    _migrate_tasks_paused_status(connection)

    task = connection.execute(
        "SELECT id, title, status, result FROM tasks"
    ).fetchone()
    assert task == (1, "Preserve this task", "in_progress", "Existing task data")

    connection.execute(
        "UPDATE tasks SET status = 'paused' WHERE id = 1"
    )
    connection.commit()

    assert connection.execute(
        "SELECT status FROM tasks WHERE id = 1"
    ).fetchone() == ("paused",)

    index = connection.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type = 'index' AND name = 'idx_tasks_title_test'
        """
    ).fetchone()
    assert index is not None

    connection.close()
