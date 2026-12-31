import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

from agent.database import get_connection
from agent.activity import record_activity
from agent.model_provider import model_is_configured
from agent.runtime import execute_task_prompt


POLL_SECONDS = 5
PROGRESS_REPORT_SECONDS = 7200

_runner_task: asyncio.Task | None = None
_active_mission_task: asyncio.Task | None = None
_active_manual_tasks: dict[asyncio.Task, asyncio.AbstractEventLoop] = {}
_current_mission_id: int | None = None


def register_active_manual_task(task: asyncio.Task | None) -> None:
    """Register a task together with the event loop that owns it."""
    if task is not None:
        _active_manual_tasks[task] = task.get_loop()


def unregister_active_manual_task(task: asyncio.Task | None) -> None:
    """Remove a completed or interrupted API task from tracking."""
    if task is not None:
        _active_manual_tasks.pop(task, None)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(value: datetime | None = None) -> str:
    return (value or _now()).isoformat()


def initialize_scheduler() -> None:
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS missions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                department TEXT NOT NULL DEFAULT 'General',
                priority TEXT NOT NULL DEFAULT 'normal',
                status TEXT NOT NULL DEFAULT 'queued',
                recurring_interval_minutes INTEGER,
                next_run_at TEXT NOT NULL,
                last_run_at TEXT,
                last_result TEXT NOT NULL DEFAULT '',
                run_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS mission_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mission_id INTEGER NOT NULL,
                started_at TEXT NOT NULL,
                completed_at TEXT,
                status TEXT NOT NULL,
                result TEXT NOT NULL DEFAULT '',
                FOREIGN KEY(mission_id) REFERENCES missions(id) ON DELETE CASCADE
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS scheduler_state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_missions_queue
            ON missions(status, next_run_at, priority)
        """)

        connection.execute("""
            INSERT OR IGNORE INTO scheduler_state (key, value)
            VALUES ('progress_report_started_at', ?)
        """, (_stamp(),))

        # Missions remain globally paused until the founder explicitly resumes them.
        connection.execute("""
            INSERT INTO scheduler_state (key, value)
            VALUES ('global_paused', 'true')
            ON CONFLICT(key) DO UPDATE SET value = 'true'
        """)

        connection.execute(
            "INSERT OR IGNORE INTO scheduler_state (key, value) "
            "VALUES ('emergency_stopped', 'false')"
        )

        # Recover work interrupted by a previous process shutdown.
        connection.execute("""
            UPDATE missions
            SET status = 'queued', updated_at = ?
            WHERE status = 'running'
        """, (_stamp(),))


def is_emergency_stopped() -> bool:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT value FROM scheduler_state WHERE key = 'emergency_stopped'"
        ).fetchone()
    return row is None or row["value"].lower() != "false"


def clear_emergency_stop() -> dict[str, Any]:
    updated_at = _stamp()
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO scheduler_state (key, value) "
            "VALUES ('emergency_stopped', 'false') "
            "ON CONFLICT(key) DO UPDATE SET value = 'false'"
        )

    record_activity(
        "emergency_stop_cleared",
        "Emergency stop latch cleared. Global pause remains enabled.",
        {"updated_at": updated_at, "globally_paused": True},
    )
    return {"emergency_stopped": False, "globally_paused": True}


async def trigger_emergency_stop() -> dict[str, Any]:
    updated_at = _stamp()

    # Persist both safeguards before interrupting any active work.
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO scheduler_state (key, value) "
            "VALUES ('emergency_stopped', 'true') "
            "ON CONFLICT(key) DO UPDATE SET value = 'true'"
        )
        connection.execute(
            "INSERT INTO scheduler_state (key, value) "
            "VALUES ('global_paused', 'true') "
            "ON CONFLICT(key) DO UPDATE SET value = 'true'"
        )

    record_activity(
        "emergency_stop_triggered",
        "Emergency stop activated. Mission execution is halted.",
        {"updated_at": updated_at},
    )

    # Cancel tasks on their owning loops. API requests and tests may run
    # on different threads/event loops, so direct cross-loop task.cancel()
    # is not thread-safe.
    current = asyncio.current_task()
    current_loop = asyncio.get_running_loop()

    active_items = list(_active_manual_tasks.items())
    if _active_mission_task is not None:
        active_items.append(
            (_active_mission_task, _active_mission_task.get_loop())
        )

    same_loop_tasks = []
    seen = set()

    for task, owning_loop in active_items:
        if task is current or task in seen or task.done():
            continue
        seen.add(task)

        if owning_loop is current_loop:
            task.cancel()
            same_loop_tasks.append(task)
        elif not owning_loop.is_closed():
            try:
                owning_loop.call_soon_threadsafe(task.cancel)
            except RuntimeError:
                # The owning loop may have closed during shutdown.
                pass

    # Only await tasks owned by this event loop. Cross-loop tasks receive
    # cancellation on their own loop and finish their own cleanup there.
    if same_loop_tasks:
        await asyncio.gather(*same_loop_tasks, return_exceptions=True)

    return {
        "emergency_stopped": True,
        "globally_paused": True,
        "updated_at": updated_at,
    }


def is_globally_paused() -> bool:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT value FROM scheduler_state WHERE key = 'global_paused'"
        ).fetchone()
    return row is None or row["value"].lower() != "false"


def set_global_pause(paused: bool) -> dict[str, Any]:
    if not paused and is_emergency_stopped():
        raise ValueError(
            "Emergency stop is active. Clear the emergency stop before resuming."
        )

    value = "true" if paused else "false"
    updated_at = _stamp()

    with get_connection() as connection:
        connection.execute(
            "INSERT INTO scheduler_state (key, value) "
            "VALUES ('global_paused', ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (value,),
        )

    record_activity(
        "scheduler_globally_paused" if paused else "scheduler_globally_resumed",
        "Global mission scheduler paused." if paused
        else "Global mission scheduler resumed.",
        {"globally_paused": paused, "updated_at": updated_at},
    )

    return {"globally_paused": paused, "updated_at": updated_at}


def create_mission(
    title: str,
    description: str = "",
    department: str = "General",
    priority: str = "normal",
    recurring_interval_minutes: int | None = None,
) -> dict[str, Any]:
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Mission title cannot be empty.")
    if priority not in {"low", "normal", "high", "urgent"}:
        raise ValueError("Invalid mission priority.")
    if recurring_interval_minutes is not None and not 5 <= recurring_interval_minutes <= 10080:
        raise ValueError("Recurring interval must be between 5 and 10080 minutes.")

    now = _stamp()
    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO missions (
                title, description, department, priority, status,
                recurring_interval_minutes, next_run_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, 'queued', ?, ?, ?, ?)
        """, (
            clean_title, description, department.strip() or "General",
            priority, recurring_interval_minutes, now, now, now
        ))
        row = connection.execute(
            "SELECT * FROM missions WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
        mission = dict(row)

    record_activity(
        "mission_created",
        f"Mission created: {clean_title}",
        {"mission_id": mission["id"], "department": mission["department"]}
    )
    return mission


def list_missions(limit: int = 100) -> list[dict[str, Any]]:
    safe_limit = max(1, min(limit, 250))
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM missions ORDER BY created_at DESC, id DESC LIMIT ?",
            (safe_limit,)
        ).fetchall()
        return [dict(row) for row in rows]


def get_mission(mission_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM missions WHERE id = ?", (mission_id,)
        ).fetchone()
        return dict(row) if row else None


def set_mission_status(mission_id: int, status: str) -> dict[str, Any] | None:
    if status not in {"paused", "queued"}:
        raise ValueError("Unsupported mission status.")

    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM missions WHERE id = ?", (mission_id,)
        ).fetchone()
        if row is None:
            return None
        if row["status"] == "running":
            raise ValueError("A running mission cannot be paused through this control.")
        if row["status"] in {"completed", "failed"} and status == "paused":
            raise ValueError("A finished mission cannot be paused.")

        connection.execute(
            "UPDATE missions SET status = ?, updated_at = ? WHERE id = ?",
            (status, _stamp(), mission_id)
        )
        updated = connection.execute(
            "SELECT * FROM missions WHERE id = ?", (mission_id,)
        ).fetchone()
        return dict(updated)


def scheduler_status() -> dict[str, Any]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT status, COUNT(*) AS total FROM missions GROUP BY status"
        ).fetchall()
        counts = {row["status"]: row["total"] for row in rows}
        state = connection.execute(
            "SELECT value FROM scheduler_state WHERE key = 'last_progress_report_at'"
        ).fetchone()
        pause_state = connection.execute(
            "SELECT value FROM scheduler_state WHERE key = 'global_paused'"
        ).fetchone()
        emergency_state = connection.execute(
            "SELECT value FROM scheduler_state WHERE key = 'emergency_stopped'"
        ).fetchone()

    return {
        "emergency_stopped": (
            emergency_state is None
            or emergency_state["value"].lower() != "false"
        ),
        "globally_paused": (
            pause_state is None or pause_state["value"].lower() != "false"
        ),
        "running": _runner_task is not None and not _runner_task.done(),
        "continuous_operation": True,
        "sleep_schedule": False,
        "worker_limit": 1,
        "current_mission_id": _current_mission_id,
        "queued": counts.get("queued", 0),
        "running_missions": counts.get("running", 0),
        "paused": counts.get("paused", 0),
        "completed": counts.get("completed", 0),
        "failed": counts.get("failed", 0),
        "last_progress_report_at": state["value"] if state else None,
        "progress_report_interval_seconds": PROGRESS_REPORT_SECONDS,
        "host_requirement": "The computer and Agent-0001 backend must remain running."
    }


async def _execute_mission(mission: dict[str, Any]) -> None:
    global _current_mission_id
    mission_id = mission["id"]
    started = _stamp()
    _current_mission_id = mission_id

    with get_connection() as connection:
        connection.execute(
            "UPDATE missions SET status = 'running', last_run_at = ?, updated_at = ? WHERE id = ?",
            (started, started, mission_id)
        )
        run_cursor = connection.execute("""
            INSERT INTO mission_runs (mission_id, started_at, status)
            VALUES (?, ?, 'running')
        """, (mission_id, started))
        run_id = run_cursor.lastrowid

    record_activity(
        "mission_started",
        f"Buddy started mission: {mission['title']}",
        {"mission_id": mission_id, "department": mission["department"]}
    )

    try:
        result = await execute_task_prompt(
            mission["title"],
            (
                f"Department: {mission['department']}\n"
                f"Priority: {mission['priority']}\n"
                f"Recurring mission: {bool(mission['recurring_interval_minutes'])}\n\n"
                f"{mission['description']}\n\n"
                "This is a research and reasoning assignment. Use only capabilities "
                "actually available. Do not claim to browse, contact anyone, submit "
                "anything, spend money, place bets, or perform external actions."
            )
        )
        completed = _stamp()
        interval = mission["recurring_interval_minutes"]

        with get_connection() as connection:
            if interval:
                next_run = _stamp(_now() + timedelta(minutes=interval))
                connection.execute("""
                    UPDATE missions
                    SET status = 'queued', last_result = ?, run_count = run_count + 1,
                        next_run_at = ?, updated_at = ?
                    WHERE id = ?
                """, (result, next_run, completed, mission_id))
            else:
                connection.execute("""
                    UPDATE missions
                    SET status = 'completed', last_result = ?,
                        run_count = run_count + 1, updated_at = ?
                    WHERE id = ?
                """, (result, completed, mission_id))

            connection.execute("""
                UPDATE mission_runs
                SET status = 'completed', result = ?, completed_at = ?
                WHERE id = ?
            """, (result, completed, run_id))

        record_activity(
            "mission_completed",
            f"Buddy completed mission: {mission['title']}",
            {"mission_id": mission_id, "run_id": run_id}
        )

    except asyncio.CancelledError:
        cancelled_at = _stamp()
        reason = "Mission interrupted by emergency stop or scheduler shutdown."

        with get_connection() as connection:
            connection.execute(
                "UPDATE missions SET status = 'paused', last_result = ?, "
                "updated_at = ? WHERE id = ?",
                (reason, cancelled_at, mission_id),
            )
            connection.execute(
                "UPDATE mission_runs SET status = 'cancelled', result = ?, "
                "completed_at = ? WHERE id = ?",
                (reason, cancelled_at, run_id),
            )

        record_activity(
            "mission_cancelled",
            f"Buddy's mission was interrupted: {mission['title']}",
            {"mission_id": mission_id, "run_id": run_id, "reason": reason},
        )
        raise

    except Exception as exc:
        failed = _stamp()
        error_text = f"{type(exc).__name__}: {exc}"
        with get_connection() as connection:
            connection.execute("""
                UPDATE missions
                SET status = 'failed', last_result = ?, updated_at = ?
                WHERE id = ?
            """, (error_text, failed, mission_id))
            connection.execute("""
                UPDATE mission_runs
                SET status = 'failed', result = ?, completed_at = ?
                WHERE id = ?
            """, (error_text, failed, run_id))

        record_activity(
            "mission_failed",
            f"Buddy's mission failed: {mission['title']}",
            {"mission_id": mission_id, "error": error_text}
        )
    finally:
        _current_mission_id = None


async def _write_progress_report() -> None:
    now = _now()
    now_text = _stamp(now)

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT key, value
            FROM scheduler_state
            WHERE key IN (
                'progress_report_started_at',
                'last_progress_report_at'
            )
        """).fetchall()

        timestamps = {row["key"]: row["value"] for row in rows}
        baseline_text = (
            timestamps.get("last_progress_report_at")
            or timestamps.get("progress_report_started_at")
        )

        if baseline_text is None:
            return

        baseline = datetime.fromisoformat(baseline_text)
        if (now - baseline).total_seconds() < PROGRESS_REPORT_SECONDS:
            return

        counts = connection.execute("""
            SELECT status, COUNT(*) AS total
            FROM missions
            GROUP BY status
        """).fetchall()
        summary = {row["status"]: row["total"] for row in counts}

        connection.execute("""
            INSERT INTO scheduler_state (key, value)
            VALUES ('last_progress_report_at', ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """, (now_text,))

    record_activity(
        "progress_report",
        "Buddy's two-hour operations report: "
        + ", ".join(f"{key}: {value}" for key, value in summary.items()),
        {"mission_counts": summary, "reported_at": now_text}
    )


async def _runner() -> None:
    global _active_mission_task

    while True:
        await _write_progress_report()

        # Recurring definitions are inert unless the founder approved and enabled them.
        if not is_globally_paused() and not is_emergency_stopped():
            try:
                from agent.product_features import enqueue_due_schedules
                enqueue_due_schedules()
            except Exception as exc:
                record_activity(
                    "schedule_dispatch_error",
                    "Recurring schedule dispatcher encountered an error.",
                    {"error": f"{type(exc).__name__}: {exc}"},
                )

        if (
            not is_globally_paused()
            and not is_emergency_stopped()
            and model_is_configured()
        ):
            with get_connection() as connection:
                row = connection.execute("""
                    SELECT * FROM missions
                    WHERE status = 'queued' AND next_run_at <= ?
                    ORDER BY
                        CASE priority
                            WHEN 'urgent' THEN 0
                            WHEN 'high' THEN 1
                            WHEN 'normal' THEN 2
                            ELSE 3
                        END,
                        next_run_at ASC, id ASC
                    LIMIT 1
                """, (_stamp(),)).fetchone()
                mission = dict(row) if row else None

            if mission:
                active = asyncio.create_task(
                    _execute_mission(mission),
                    name=f"agent-0001-mission-{mission['id']}",
                )
                _active_mission_task = active
                try:
                    await active
                except asyncio.CancelledError:
                    current = asyncio.current_task()
                    # A cancelled child mission must not cancel this runner.
                    # Cancellation of the runner itself must still propagate.
                    if current is not None and current.cancelling():
                        raise
                finally:
                    if _active_mission_task is active:
                        _active_mission_task = None

        await asyncio.sleep(POLL_SECONDS)


def start_scheduler() -> None:
    global _runner_task
    if _runner_task is None or _runner_task.done():
        _runner_task = asyncio.create_task(_runner(), name="agent-0001-mission-scheduler")


async def stop_scheduler() -> None:
    global _runner_task
    if _runner_task is not None:
        _runner_task.cancel()
        try:
            await _runner_task
        except asyncio.CancelledError:
            pass
        _runner_task = None
