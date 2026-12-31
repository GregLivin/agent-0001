"""Founder-protected product features for Agent-0001.

All records are local SQLite data. This module does not perform web research,
communications, purchases, trades, bets, or other external actions.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent.database import get_connection
from agent.activity import record_activity

router = APIRouter(prefix="/api", tags=["Buddy product features"])

DEPARTMENTS = [
    ("chief-ai-coordinator", "Chief AI Coordinator", "Coordinates priorities, missions, and department reporting."),
    ("business-revenue", "Business & Revenue", "Evaluates business concepts, opportunities, costs, and revenue plans."),
    ("ai-robotics", "AI & Robotics Innovation", "Develops local AI, software, automation, and robotics concepts."),
    ("finance-market", "Finance & Market Intelligence", "Maintains financial research and simulated portfolio records only."),
    ("real-estate", "Real Estate", "Prepares property research reports when an approved source is available."),
    ("career-job-guru", "Career & Job Guru", "Prepares job-search and application materials for founder review."),
    ("sports-intelligence", "Sports Intelligence", "Analyzes sports data and evaluates predictions; no wagering."),
    ("maintenance-security", "Maintenance & Security", "Tracks maintenance, security checks, backups, and system health."),
]

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def initialize_product_features() -> None:
    """Create additive product tables and seed approved department definitions."""
    with get_connection() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS departments (
            slug TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            enabled INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS department_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_slug TEXT NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            report_kind TEXT NOT NULL DEFAULT 'general',
            evidence_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL,
            FOREIGN KEY(department_slug) REFERENCES departments(slug)
        );
        CREATE INDEX IF NOT EXISTS idx_department_reports
            ON department_reports(department_slug, id DESC);
        CREATE TABLE IF NOT EXISTS knowledge_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'general',
            source TEXT NOT NULL DEFAULT 'founder',
            source_uri TEXT NOT NULL DEFAULT '',
            confidence REAL NOT NULL DEFAULT 1.0,
            verification_status TEXT NOT NULL DEFAULT 'unverified'
                CHECK(verification_status IN ('verified','unverified','assumption','plan')),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_knowledge_category
            ON knowledge_items(category, id DESC);
        CREATE TABLE IF NOT EXISTS achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'milestone',
            tier TEXT NOT NULL DEFAULT 'bronze'
                CHECK(tier IN ('bronze','silver','gold','platinum')),
            status TEXT NOT NULL DEFAULT 'proposed'
                CHECK(status IN ('proposed','verified','rejected')),
            criteria TEXT NOT NULL DEFAULT '',
            evidence_json TEXT NOT NULL DEFAULT '[]',
            awarded_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_achievements_status
            ON achievements(status, id DESC);
        CREATE TABLE IF NOT EXISTS simulated_portfolios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            cash_balance TEXT NOT NULL DEFAULT '10000.00',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS simulated_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            portfolio_id INTEGER NOT NULL,
            symbol TEXT NOT NULL,
            transaction_type TEXT NOT NULL
                CHECK(transaction_type IN ('buy','sell','deposit','withdraw')),
            quantity TEXT NOT NULL,
            unit_price TEXT NOT NULL,
            total TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(portfolio_id) REFERENCES simulated_portfolios(id)
        );
        CREATE INDEX IF NOT EXISTS idx_sim_transactions
            ON simulated_transactions(portfolio_id, id DESC);
        CREATE TABLE IF NOT EXISTS simulated_positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            portfolio_id INTEGER NOT NULL,
            symbol TEXT NOT NULL,
            quantity TEXT NOT NULL,
            average_cost TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(portfolio_id, symbol),
            FOREIGN KEY(portfolio_id) REFERENCES simulated_portfolios(id)
        );
        CREATE TABLE IF NOT EXISTS research_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_slug TEXT NOT NULL,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            body TEXT NOT NULL,
            sources_json TEXT NOT NULL DEFAULT '[]',
            evidence_status TEXT NOT NULL DEFAULT 'local_only'
                CHECK(evidence_status IN ('local_only','source_verified','unverified')),
            created_at TEXT NOT NULL,
            FOREIGN KEY(department_slug) REFERENCES departments(slug)
        );
        CREATE TABLE IF NOT EXISTS founder_inbox (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT NOT NULL,
            recipient TEXT NOT NULL,
            subject TEXT NOT NULL,
            body TEXT NOT NULL,
            message_type TEXT NOT NULL DEFAULT 'internal',
            read_at TEXT,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_founder_inbox
            ON founder_inbox(recipient, read_at, id DESC);
        CREATE TABLE IF NOT EXISTS system_change_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor TEXT NOT NULL,
            change_type TEXT NOT NULL,
            description TEXT NOT NULL,
            details_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS mission_schedule_definitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            department_slug TEXT NOT NULL,
            mission_title TEXT NOT NULL,
            mission_description TEXT NOT NULL,
            timezone TEXT NOT NULL DEFAULT 'America/Chicago',
            schedule_json TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 0,
            founder_approved INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            last_enqueued_for TEXT,
            FOREIGN KEY(department_slug) REFERENCES departments(slug)
        );
        """)
        schedule_columns = {row['name'] for row in db.execute('PRAGMA table_info(mission_schedule_definitions)').fetchall()}
        if 'last_enqueued_for' not in schedule_columns:
            db.execute('ALTER TABLE mission_schedule_definitions ADD COLUMN last_enqueued_for TEXT')
        now = _now()
        for slug, name, description in DEPARTMENTS:
            db.execute(
                """INSERT INTO departments(slug,name,description,created_at,updated_at)
                   VALUES(?,?,?,?,?)
                   ON CONFLICT(slug) DO UPDATE SET
                     name=excluded.name, description=excluded.description,
                     updated_at=excluded.updated_at""",
                (slug, name, description, now, now),
            )
        property_schedule = db.execute(
            "SELECT id FROM mission_schedule_definitions WHERE name=? LIMIT 1",
            ("Weekday Property Search Report",),
        ).fetchone()
        if property_schedule is None:
            db.execute(
                """INSERT INTO mission_schedule_definitions
                   (name,department_slug,mission_title,mission_description,timezone,schedule_json,
                    enabled,founder_approved,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,0,0,?,?)""",
                ("Weekday Property Search Report", "real-estate",
                 "Prepare weekday property search report",
                 "Prepare a report only from evidence available locally. If current listing data is unavailable, clearly state that no live search was performed.",
                 "America/Chicago", json.dumps({"frequency":"weekly","days":[0,1,2,3,4],"time":"06:00"}),
                 now, now),
            )
        row = db.execute("SELECT id FROM simulated_portfolios ORDER BY id LIMIT 1").fetchone()
        if row is None:
            db.execute(
                "INSERT INTO simulated_portfolios(name,currency,cash_balance,created_at,updated_at) VALUES(?,?,?,?,?)",
                ("Buddy Simulated Portfolio", "USD", "10000.00", now, now),
            )

class ReportCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=30000)
    report_kind: str = Field(default="general", max_length=80)
    evidence: list[dict[str, Any]] = Field(default_factory=list, max_length=100)

class KnowledgeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=30000)
    category: str = Field(default="general", max_length=80)
    source: str = Field(default="founder", max_length=160)
    source_uri: str = Field(default="", max_length=2000)
    confidence: float = Field(default=1.0, ge=0, le=1)
    verification_status: Literal["verified","unverified","assumption","plan"] = "unverified"

class AchievementCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    category: str = Field(default="milestone", max_length=80)
    tier: Literal["bronze","silver","gold","platinum"] = "bronze"
    criteria: str = Field(default="", max_length=5000)
    evidence: list[dict[str, Any]] = Field(default_factory=list, max_length=100)

class AchievementDecision(BaseModel):
    decision: Literal["verified","rejected"]
    note: str = Field(default="", max_length=1000)

class SimulatedTransactionCreate(BaseModel):
    symbol: str = Field(min_length=1, max_length=24)
    transaction_type: Literal["buy","sell","deposit","withdraw"]
    quantity: Decimal = Field(gt=0, max_digits=20, decimal_places=8)
    unit_price: Decimal = Field(ge=0, max_digits=20, decimal_places=8)
    notes: str = Field(default="", max_length=1000)

class ResearchReportCreate(BaseModel):
    department_slug: str
    title: str = Field(min_length=1, max_length=200)
    summary: str = Field(default="", max_length=5000)
    body: str = Field(min_length=1, max_length=30000)
    sources: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    evidence_status: Literal["local_only","source_verified","unverified"] = "local_only"

class InboxMessageCreate(BaseModel):
    recipient: Literal["founder","buddy"] = "founder"
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=12000)
    message_type: Literal["internal","report","alert"] = "internal"

class ChangeLogCreate(BaseModel):
    actor: Literal['founder','buddy'] = 'founder'
    change_type: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=3000)

class ScheduleApproval(BaseModel):
    enabled: bool

class ScheduleDefinitionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    department_slug: str
    mission_title: str = Field(min_length=1, max_length=200)
    mission_description: str = Field(default="", max_length=10000)
    timezone: str = Field(default="America/Chicago", max_length=80)
    schedule: dict[str, Any]

@router.get("/departments")
def get_departments() -> list[dict[str, Any]]:
    with get_connection() as db:
        return [dict(r) for r in db.execute("SELECT * FROM departments ORDER BY name")]

@router.get("/departments/{slug}/reports")
def get_department_reports(slug: str, limit: int = 50) -> list[dict[str, Any]]:
    safe = max(1, min(limit, 200))
    with get_connection() as db:
        if db.execute("SELECT 1 FROM departments WHERE slug=?", (slug,)).fetchone() is None:
            raise HTTPException(404, "Department not found")
        rows = db.execute("SELECT * FROM department_reports WHERE department_slug=? ORDER BY id DESC LIMIT ?", (slug,safe)).fetchall()
        result = []
        for row in rows:
            item = dict(row); item["evidence"] = json.loads(item.pop("evidence_json")); result.append(item)
        return result

@router.post("/departments/{slug}/reports", status_code=201)
def post_department_report(slug: str, payload: ReportCreate) -> dict[str, Any]:
    now = _now()
    with get_connection() as db:
        if db.execute("SELECT 1 FROM departments WHERE slug=?", (slug,)).fetchone() is None:
            raise HTTPException(404, "Department not found")
        cur = db.execute(
            "INSERT INTO department_reports(department_slug,title,body,report_kind,evidence_json,created_at) VALUES(?,?,?,?,?,?)",
            (slug,payload.title,payload.body,payload.report_kind,json.dumps(payload.evidence),now),
        )
        row = db.execute("SELECT * FROM department_reports WHERE id=?", (cur.lastrowid,)).fetchone()
        item = dict(row); item["evidence"] = json.loads(item.pop("evidence_json"))
    record_activity("department_report_created", payload.title, {"department":slug,"report_id":item["id"]})
    return item

@router.get("/knowledge")
def get_knowledge(q: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    safe = max(1,min(limit,250))
    with get_connection() as db:
        if q:
            rows = db.execute(
                """SELECT * FROM knowledge_items WHERE title LIKE ? OR content LIKE ?
                   ORDER BY id DESC LIMIT ?""", (f"%{q}%",f"%{q}%",safe)
            ).fetchall()
        else:
            rows = db.execute("SELECT * FROM knowledge_items ORDER BY id DESC LIMIT ?",(safe,)).fetchall()
        return [dict(r) for r in rows]

@router.post("/knowledge", status_code=201)
def post_knowledge(payload: KnowledgeCreate) -> dict[str, Any]:
    now = _now()
    with get_connection() as db:
        cur = db.execute(
            """INSERT INTO knowledge_items(title,content,category,source,source_uri,confidence,
               verification_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)""",
            (payload.title,payload.content,payload.category,payload.source,payload.source_uri,
             payload.confidence,payload.verification_status,now,now),
        )
        item = dict(db.execute("SELECT * FROM knowledge_items WHERE id=?",(cur.lastrowid,)).fetchone())
    record_activity("knowledge_item_saved",payload.title,{"knowledge_id":item["id"],"verification_status":payload.verification_status})
    return item

@router.get("/achievements")
def get_achievements(status: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    safe = max(1,min(limit,250))
    with get_connection() as db:
        if status and status not in {"proposed","verified","rejected"}:
            raise HTTPException(422,"Invalid achievement status")
        rows = db.execute(
            "SELECT * FROM achievements WHERE (? IS NULL OR status=?) ORDER BY id DESC LIMIT ?",
            (status,status,safe),
        ).fetchall()
        result=[]
        for row in rows:
            item=dict(row); item["evidence"]=json.loads(item.pop("evidence_json")); result.append(item)
        return result

@router.post("/achievements", status_code=201)
def post_achievement(payload: AchievementCreate) -> dict[str, Any]:
    now=_now()
    with get_connection() as db:
        cur=db.execute(
            """INSERT INTO achievements(title,description,category,tier,status,criteria,evidence_json,created_at,updated_at)
               VALUES(?,?,?,?, 'proposed',?,?,?,?)""",
            (payload.title,payload.description,payload.category,payload.tier,payload.criteria,json.dumps(payload.evidence),now,now),
        )
        item=dict(db.execute("SELECT * FROM achievements WHERE id=?",(cur.lastrowid,)).fetchone())
        item["evidence"]=json.loads(item.pop("evidence_json"))
    record_activity("achievement_proposed",payload.title,{"achievement_id":item["id"]})
    return item

@router.post("/achievements/{achievement_id}/decision")
def decide_achievement(achievement_id: int, payload: AchievementDecision) -> dict[str, Any]:
    now=_now()
    with get_connection() as db:
        row=db.execute("SELECT * FROM achievements WHERE id=?",(achievement_id,)).fetchone()
        if row is None: raise HTTPException(404,"Achievement not found")
        if row["status"] != "proposed": raise HTTPException(409,"Only proposed achievements can be decided")
        db.execute("UPDATE achievements SET status=?,awarded_at=?,updated_at=? WHERE id=?",
                   (payload.decision,now,now,achievement_id))
        item=dict(db.execute("SELECT * FROM achievements WHERE id=?",(achievement_id,)).fetchone())
        item["evidence"]=json.loads(item.pop("evidence_json"))
    record_activity("achievement_"+payload.decision,item["title"],{"achievement_id":achievement_id,"founder_note":payload.note})
    return item

@router.get("/finance/portfolio")
def get_simulated_portfolio() -> dict[str, Any]:
    with get_connection() as db:
        portfolio=db.execute("SELECT * FROM simulated_portfolios ORDER BY id LIMIT 1").fetchone()
        transactions=db.execute("SELECT * FROM simulated_transactions WHERE portfolio_id=? ORDER BY id DESC LIMIT 100",(portfolio["id"],)).fetchall()
    return {"portfolio":dict(portfolio),"transactions":[dict(r) for r in transactions],"mode":"SIMULATION_ONLY"}

@router.post("/finance/transactions", status_code=201)
def post_simulated_transaction(payload: SimulatedTransactionCreate) -> dict[str, Any]:
    """Record a simulated transaction; this endpoint cannot access a broker."""
    symbol=payload.symbol.strip().upper()
    if payload.transaction_type in {"deposit","withdraw"} and symbol not in {"CASH","USD"}:
        raise HTTPException(422,"Cash transactions must use symbol CASH or USD")
    total=(payload.quantity*payload.unit_price).quantize(Decimal("0.00000001"))
    now=_now()
    with get_connection() as db:
        portfolio=db.execute("SELECT * FROM simulated_portfolios ORDER BY id LIMIT 1").fetchone()
        balance=Decimal(portfolio["cash_balance"])
        if payload.transaction_type in {"buy","withdraw"}:
            if total > balance: raise HTTPException(409,"Insufficient simulated cash balance")
            balance-=total
        else:
            balance+=total

        if payload.transaction_type == "buy":
            position = db.execute(
                "SELECT * FROM simulated_positions WHERE portfolio_id=? AND symbol=?",
                (portfolio["id"], symbol),
            ).fetchone()
            old_quantity = Decimal(position["quantity"]) if position else Decimal("0")
            old_cost = Decimal(position["average_cost"]) if position else Decimal("0")
            new_quantity = old_quantity + payload.quantity
            average_cost = ((old_quantity * old_cost + total) / new_quantity).quantize(Decimal("0.00000001"))
            db.execute(
                """INSERT INTO simulated_positions(portfolio_id,symbol,quantity,average_cost,updated_at)
                   VALUES(?,?,?,?,?)
                   ON CONFLICT(portfolio_id,symbol) DO UPDATE SET
                     quantity=excluded.quantity,average_cost=excluded.average_cost,updated_at=excluded.updated_at""",
                (portfolio["id"],symbol,str(new_quantity),str(average_cost),now),
            )
        elif payload.transaction_type == "sell":
            position = db.execute(
                "SELECT * FROM simulated_positions WHERE portfolio_id=? AND symbol=?",
                (portfolio["id"], symbol),
            ).fetchone()
            if position is None or Decimal(position["quantity"]) < payload.quantity:
                raise HTTPException(409,"Insufficient simulated position quantity")
            remaining = Decimal(position["quantity"]) - payload.quantity
            if remaining == 0:
                db.execute("DELETE FROM simulated_positions WHERE id=?", (position["id"],))
            else:
                db.execute(
                    "UPDATE simulated_positions SET quantity=?,updated_at=? WHERE id=?",
                    (str(remaining),now,position["id"]),
                )

        db.execute("UPDATE simulated_portfolios SET cash_balance=?,updated_at=? WHERE id=?",
                   (str(balance.quantize(Decimal("0.01"))),now,portfolio["id"]))
        cur=db.execute(
            """INSERT INTO simulated_transactions(portfolio_id,symbol,transaction_type,quantity,unit_price,total,notes,created_at)
               VALUES(?,?,?,?,?,?,?,?)""",
            (portfolio["id"],symbol,payload.transaction_type,str(payload.quantity),str(payload.unit_price),str(total),payload.notes,now),
        )
        item=dict(db.execute("SELECT * FROM simulated_transactions WHERE id=?",(cur.lastrowid,)).fetchone())
    record_activity("simulated_finance_transaction",f"SIMULATED {payload.transaction_type.upper()} {symbol}",{"transaction_id":item["id"],"total":str(total)})
    return {"transaction":item,"portfolio_cash_balance":str(balance.quantize(Decimal("0.01"))),"mode":"SIMULATION_ONLY"}

@router.get("/research/reports")
def get_research_reports(department_slug: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    safe=max(1,min(limit,250))
    with get_connection() as db:
        rows=db.execute(
            """SELECT * FROM research_reports WHERE (? IS NULL OR department_slug=?)
               ORDER BY id DESC LIMIT ?""",(department_slug,department_slug,safe)
        ).fetchall()
        result=[]
        for row in rows:
            item=dict(row); item["sources"]=json.loads(item.pop("sources_json")); result.append(item)
        return result

@router.post("/research/reports", status_code=201)
def post_research_report(payload: ResearchReportCreate) -> dict[str, Any]:
    now=_now()
    with get_connection() as db:
        if db.execute("SELECT 1 FROM departments WHERE slug=?",(payload.department_slug,)).fetchone() is None:
            raise HTTPException(422,"Unknown department")
        cur=db.execute(
            """INSERT INTO research_reports(department_slug,title,summary,body,sources_json,evidence_status,created_at)
               VALUES(?,?,?,?,?,?,?)""",
            (payload.department_slug,payload.title,payload.summary,payload.body,json.dumps(payload.sources),payload.evidence_status,now),
        )
        item=dict(db.execute("SELECT * FROM research_reports WHERE id=?",(cur.lastrowid,)).fetchone())
        item["sources"]=json.loads(item.pop("sources_json"))
    record_activity("research_report_saved",payload.title,{"report_id":item["id"],"evidence_status":payload.evidence_status})
    return item

@router.get("/inbox")
def get_inbox(recipient: Literal["founder","buddy"]="founder", unread_only: bool=False, limit: int=100) -> list[dict[str, Any]]:
    safe=max(1,min(limit,250))
    with get_connection() as db:
        rows=db.execute(
            """SELECT * FROM founder_inbox WHERE recipient=? AND (?=0 OR read_at IS NULL)
               ORDER BY id DESC LIMIT ?""",(recipient,1 if unread_only else 0,safe)
        ).fetchall()
        return [dict(r) for r in rows]

@router.post("/inbox", status_code=201)
def post_inbox_message(payload: InboxMessageCreate) -> dict[str, Any]:
    now=_now()
    sender="buddy" if payload.recipient=="founder" else "founder"
    with get_connection() as db:
        cur=db.execute(
            "INSERT INTO founder_inbox(sender,recipient,subject,body,message_type,created_at) VALUES(?,?,?,?,?,?)",
            (sender,payload.recipient,payload.subject,payload.body,payload.message_type,now),
        )
        item=dict(db.execute("SELECT * FROM founder_inbox WHERE id=?",(cur.lastrowid,)).fetchone())
    return item

@router.post("/inbox/{message_id}/read")
def mark_inbox_read(message_id: int) -> dict[str, Any]:
    with get_connection() as db:
        cur=db.execute("UPDATE founder_inbox SET read_at=? WHERE id=?",( _now(),message_id))
        if cur.rowcount==0: raise HTTPException(404,"Message not found")
        return dict(db.execute("SELECT * FROM founder_inbox WHERE id=?",(message_id,)).fetchone())

@router.get("/maintenance/change-log")
def get_change_log(limit: int=100) -> list[dict[str, Any]]:
    safe=max(1,min(limit,250))
    with get_connection() as db:
        return [dict(r) for r in db.execute("SELECT * FROM system_change_log ORDER BY id DESC LIMIT ?",(safe,))]

@router.post("/maintenance/change-log", status_code=201)
def post_change_log(payload: ChangeLogCreate) -> dict[str, Any]:
    now=_now()
    with get_connection() as db:
        cur=db.execute("INSERT INTO system_change_log(actor,change_type,description,created_at) VALUES(?,?,?,?)",(payload.actor,payload.change_type,payload.description,now))
        return dict(db.execute("SELECT * FROM system_change_log WHERE id=?",(cur.lastrowid,)).fetchone())

@router.get("/mission-schedules")
def get_mission_schedules() -> list[dict[str, Any]]:
    with get_connection() as db:
        rows=db.execute("SELECT * FROM mission_schedule_definitions ORDER BY id").fetchall()
        result=[]
        for row in rows:
            item=dict(row); item["schedule"]=json.loads(item.pop("schedule_json")); result.append(item)
        return result

@router.post("/mission-schedules", status_code=201)
def post_mission_schedule(payload: ScheduleDefinitionCreate) -> dict[str, Any]:
    """Store a schedule definition disabled until the founder approves it."""
    now=_now()
    with get_connection() as db:
        if db.execute("SELECT 1 FROM departments WHERE slug=?",(payload.department_slug,)).fetchone() is None:
            raise HTTPException(422,"Unknown department")
        cur=db.execute(
            """INSERT INTO mission_schedule_definitions(name,department_slug,mission_title,mission_description,
               timezone,schedule_json,enabled,founder_approved,created_at,updated_at)
               VALUES(?,?,?,?,?,?,0,0,?,?)""",
            (payload.name,payload.department_slug,payload.mission_title,payload.mission_description,
             payload.timezone,json.dumps(payload.schedule),now,now),
        )
        item=dict(db.execute("SELECT * FROM mission_schedule_definitions WHERE id=?",(cur.lastrowid,)).fetchone())
        item["schedule"]=json.loads(item.pop("schedule_json"))
    record_activity("mission_schedule_proposed",payload.name,{"schedule_id":item["id"],"enabled":False})
    return item


@router.put("/mission-schedules/{schedule_id}/approval")
def approve_mission_schedule(schedule_id: int, payload: ScheduleApproval) -> dict[str, Any]:
    """Founder-session protected schedule enable/disable operation."""
    now = _now()
    with get_connection() as db:
        row = db.execute("SELECT * FROM mission_schedule_definitions WHERE id=?", (schedule_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Mission schedule not found")
        config = json.loads(row["schedule_json"])
        if payload.enabled:
            try:
                ZoneInfo(row["timezone"])
            except ZoneInfoNotFoundError as exc:
                raise HTTPException(422, "Unknown schedule timezone") from exc
            time_value = config.get("time")
            try:
                hour, minute = (int(part) for part in time_value.split(":"))
                if len(time_value) != 5 or not (0 <= hour <= 23 and 0 <= minute <= 59):
                    raise ValueError
            except (AttributeError, TypeError, ValueError) as exc:
                raise HTTPException(422, "Set a valid local schedule time using HH:MM") from exc
            frequency = config.get("frequency")
            if frequency not in {"daily", "weekly"}:
                raise HTTPException(422, "Schedule frequency must be daily or weekly")
            if frequency == "weekly":
                days = config.get("days")
                if not isinstance(days, list) or not days or any(type(day) is not int or day < 0 or day > 6 for day in days):
                    raise HTTPException(422, "Weekly schedules require days numbered 0 through 6")
        db.execute(
            "UPDATE mission_schedule_definitions SET enabled=?,founder_approved=?,updated_at=? WHERE id=?",
            (1 if payload.enabled else 0, 1 if payload.enabled else 0, now, schedule_id),
        )
        item = dict(db.execute("SELECT * FROM mission_schedule_definitions WHERE id=?", (schedule_id,)).fetchone())
        item["schedule"] = json.loads(item.pop("schedule_json"))
    record_activity("mission_schedule_approved" if payload.enabled else "mission_schedule_disabled",
                    item["name"], {"schedule_id": schedule_id, "enabled": payload.enabled})
    return item


def enqueue_due_schedules() -> int:
    """Queue due local reasoning missions only for founder-approved schedules."""
    from agent.scheduler import create_mission
    now_utc = datetime.now(timezone.utc)
    with get_connection() as db:
        rows = db.execute(
            "SELECT * FROM mission_schedule_definitions WHERE enabled=1 AND founder_approved=1"
        ).fetchall()
    queued = 0
    for row in rows:
        try:
            local_now = now_utc.astimezone(ZoneInfo(row["timezone"]))
            config = json.loads(row["schedule_json"])
            if local_now.strftime("%H:%M") != config.get("time"):
                continue
            frequency = config.get("frequency")
            if frequency == "weekly" and local_now.weekday() not in config.get("days", []):
                continue
            if frequency not in {"daily", "weekly"}:
                continue
            run_key = local_now.strftime("%Y-%m-%dT%H:%M")
            if row["last_enqueued_for"] == run_key:
                continue
            mission = create_mission(
                row["mission_title"], row["mission_description"],
                row["department_slug"], "normal", None,
            )
            with get_connection() as db:
                db.execute(
                    "UPDATE mission_schedule_definitions SET last_enqueued_for=?,updated_at=? WHERE id=?",
                    (run_key, _now(), row["id"]),
                )
            record_activity("scheduled_mission_enqueued", row["name"],
                            {"schedule_id": row["id"], "mission_id": mission["id"], "scheduled_for": run_key})
            queued += 1
        except (ValueError, ZoneInfoNotFoundError, json.JSONDecodeError) as exc:
            record_activity("scheduled_mission_error", row["name"],
                            {"schedule_id": row["id"], "error": str(exc)})
    return queued
