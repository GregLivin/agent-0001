import json
import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent.database import get_connection
from agent.market_data import market_data_status
from agent.sports_intelligence import sports_status


router = APIRouter(tags=["Buddy Model Development Lab"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _id() -> str:
    return str(uuid.uuid4())


def initialize_model_lab() -> None:
    """Create additive Model Lab tables. Existing tables are not modified."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS model_lab_experiments (
                experiment_id TEXT PRIMARY KEY,
                domain TEXT NOT NULL CHECK(domain IN ('nba', 'stocks', 'shared')),
                name TEXT NOT NULL,
                objective TEXT NOT NULL,
                baseline_model TEXT,
                challenger_model TEXT,
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK(status IN ('planned', 'running', 'completed', 'failed', 'paused')),
                mode TEXT NOT NULL DEFAULT 'shadow'
                    CHECK(mode = 'shadow'),
                config_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS model_lab_models (
                model_id TEXT PRIMARY KEY,
                domain TEXT NOT NULL CHECK(domain IN ('nba', 'stocks', 'shared')),
                model_name TEXT NOT NULL,
                model_version TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('baseline', 'challenger')),
                status TEXT NOT NULL DEFAULT 'registered'
                    CHECK(status IN ('registered', 'shadow', 'retired')),
                artifact_ref TEXT,
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                UNIQUE(domain, model_name, model_version)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS model_lab_datasets (
                dataset_id TEXT PRIMARY KEY,
                domain TEXT NOT NULL CHECK(domain IN ('nba', 'stocks', 'shared')),
                name TEXT NOT NULL,
                source TEXT NOT NULL,
                source_type TEXT NOT NULL
                    CHECK(source_type IN ('local_file', 'approved_provider', 'manual')),
                record_count INTEGER NOT NULL DEFAULT 0 CHECK(record_count >= 0),
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending', 'verified', 'rejected')),
                verification_notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS model_lab_evaluations (
                evaluation_id TEXT PRIMARY KEY,
                experiment_id TEXT NOT NULL,
                model_id TEXT NOT NULL,
                dataset_id TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                sample_count INTEGER NOT NULL CHECK(sample_count >= 0),
                provenance TEXT NOT NULL,
                result_status TEXT NOT NULL
                    CHECK(result_status IN ('pass', 'fail', 'inconclusive')),
                evaluated_at TEXT NOT NULL,
                FOREIGN KEY(experiment_id) REFERENCES model_lab_experiments(experiment_id),
                FOREIGN KEY(model_id) REFERENCES model_lab_models(model_id),
                FOREIGN KEY(dataset_id) REFERENCES model_lab_datasets(dataset_id)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_model_lab_experiments_domain
            ON model_lab_experiments(domain, created_at DESC)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_model_lab_models_domain
            ON model_lab_models(domain, created_at DESC)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_model_lab_datasets_domain
            ON model_lab_datasets(domain, created_at DESC)
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_model_lab_evaluations_experiment
            ON model_lab_evaluations(experiment_id, evaluated_at DESC)
        """)


def _all(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]


def _one(sql: str, params: tuple = ()) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(sql, params).fetchone()
        return dict(row) if row is not None else None


def _count(table: str) -> int:
    # Table names are fixed internal constants at every call site.
    row = _one(f"SELECT COUNT(*) AS total FROM {table}")
    return int(row["total"]) if row else 0


class ExperimentRequest(BaseModel):
    domain: Literal["nba", "stocks", "shared"]
    name: str = Field(min_length=2, max_length=120)
    objective: str = Field(min_length=5, max_length=2000)
    baseline_model: str | None = Field(default=None, max_length=160)
    challenger_model: str | None = Field(default=None, max_length=160)
    config: dict[str, Any] = Field(default_factory=dict)


class ModelRequest(BaseModel):
    domain: Literal["nba", "stocks", "shared"]
    model_name: str = Field(min_length=2, max_length=120)
    model_version: str = Field(min_length=1, max_length=80)
    role: Literal["baseline", "challenger"]
    description: str = Field(default="", max_length=2000)
    artifact_ref: str | None = Field(default=None, max_length=500)


class DatasetRequest(BaseModel):
    domain: Literal["nba", "stocks", "shared"]
    name: str = Field(min_length=2, max_length=120)
    source: str = Field(min_length=2, max_length=500)
    source_type: Literal["local_file", "approved_provider", "manual"]
    record_count: int = Field(default=0, ge=0, le=100_000_000)


@router.get("/api/model-lab/status")
def model_lab_status() -> dict[str, Any]:
    return {
        "module": "Buddy Model Development Lab",
        "available": True,
        "mode": "shadow_only",
        "autonomous_research": "approved",
        "production_promotion": "founder_approval_required",
        "training_execution": "not_yet_implemented",
        "counts": {
            "experiments": _count("model_lab_experiments"),
            "models": _count("model_lab_models"),
            "datasets": _count("model_lab_datasets"),
            "evaluations": _count("model_lab_evaluations"),
        },
        "data_integrity": "Only recorded database entries are counted.",
    }


@router.get("/api/model-lab/experiments")
def list_experiments(
    domain: Literal["nba", "stocks", "shared"] | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    limit = max(1, min(limit, 250))
    if domain:
        items = _all(
            "SELECT * FROM model_lab_experiments WHERE domain = ? ORDER BY created_at DESC LIMIT ?",
            (domain, limit),
        )
    else:
        items = _all(
            "SELECT * FROM model_lab_experiments ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
    for item in items:
        item["config"] = json.loads(item.pop("config_json"))
    return {"items": items, "count": len(items)}


@router.post("/api/model-lab/experiments")
def create_experiment(payload: ExperimentRequest) -> dict[str, Any]:
    experiment_id = _id()
    now = _now()
    config_json = json.dumps(payload.config, allow_nan=False)
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO model_lab_experiments (
                experiment_id, domain, name, objective,
                baseline_model, challenger_model, status, mode,
                config_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'planned', 'shadow', ?, ?, ?)
        """, (
            experiment_id, payload.domain, payload.name.strip(),
            payload.objective.strip(), payload.baseline_model,
            payload.challenger_model, config_json, now, now,
        ))
    return {
        "created": True,
        "experiment_id": experiment_id,
        "status": "planned",
        "mode": "shadow",
        "message": "Experiment registered. No training job has been started.",
    }


@router.get("/api/model-lab/models")
def list_models(
    domain: Literal["nba", "stocks", "shared"] | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    limit = max(1, min(limit, 250))
    if domain:
        items = _all(
            "SELECT * FROM model_lab_models WHERE domain = ? ORDER BY created_at DESC LIMIT ?",
            (domain, limit),
        )
    else:
        items = _all(
            "SELECT * FROM model_lab_models ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
    return {"items": items, "count": len(items)}


@router.post("/api/model-lab/models")
def register_model(payload: ModelRequest) -> dict[str, Any]:
    model_id = _id()
    now = _now()
    try:
        with get_connection() as conn:
            conn.execute("""
                INSERT INTO model_lab_models (
                    model_id, domain, model_name, model_version,
                    role, status, artifact_ref, description, created_at
                ) VALUES (?, ?, ?, ?, ?, 'registered', ?, ?, ?)
            """, (
                model_id, payload.domain, payload.model_name.strip(),
                payload.model_version.strip(), payload.role,
                payload.artifact_ref, payload.description.strip(), now,
            ))
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(status_code=409, detail="That model name and version are already registered.") from exc
        raise
    return {
        "created": True,
        "model_id": model_id,
        "status": "registered",
        "message": "Model metadata registered. No model artifact was trained or promoted.",
    }


@router.get("/api/model-lab/datasets")
def list_datasets(
    domain: Literal["nba", "stocks", "shared"] | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    limit = max(1, min(limit, 250))
    if domain:
        items = _all(
            "SELECT * FROM model_lab_datasets WHERE domain = ? ORDER BY created_at DESC LIMIT ?",
            (domain, limit),
        )
    else:
        items = _all(
            "SELECT * FROM model_lab_datasets ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
    return {"items": items, "count": len(items)}


@router.post("/api/model-lab/datasets")
def register_dataset(payload: DatasetRequest) -> dict[str, Any]:
    dataset_id = _id()
    now = _now()
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO model_lab_datasets (
                dataset_id, domain, name, source, source_type,
                record_count, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
        """, (
            dataset_id, payload.domain, payload.name.strip(),
            payload.source.strip(), payload.source_type,
            payload.record_count, now,
        ))
    return {
        "created": True,
        "dataset_id": dataset_id,
        "status": "pending",
        "message": "Dataset metadata registered. It is not approved for training until independently verified.",
    }


@router.get("/api/model-lab/evaluations")
def list_evaluations(
    experiment_id: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    limit = max(1, min(limit, 250))
    if experiment_id:
        items = _all(
            "SELECT * FROM model_lab_evaluations WHERE experiment_id = ? ORDER BY evaluated_at DESC LIMIT ?",
            (experiment_id, limit),
        )
    else:
        items = _all(
            "SELECT * FROM model_lab_evaluations ORDER BY evaluated_at DESC LIMIT ?",
            (limit,),
        )
    for item in items:
        item["metrics"] = json.loads(item.pop("metrics_json"))
    return {"items": items, "count": len(items)}


@router.get("/api/intelligence/center")
async def intelligence_center() -> dict[str, Any]:
    """Combined status view; preserves the independent NBA and stock systems."""
    market = await market_data_status()
    sports = sports_status()
    return {
        "name": "Buddy Intelligence Center",
        "generated_at": _now(),
        "systems": {
            "stocks": {
                "status": "connected" if market.get("configured") else "not_configured",
                "market_data": market,
                "research_only": True,
                "trading_enabled": False,
            },
            "nba": {
                "status": "available",
                "sports_intelligence": sports,
                "betting_enabled": False,
            },
            "model_development": {
                "status": "available",
                "mode": "shadow_only",
                "production_promotion": "founder_approval_required",
                "counts": {
                    "experiments": _count("model_lab_experiments"),
                    "models": _count("model_lab_models"),
                    "datasets": _count("model_lab_datasets"),
                    "evaluations": _count("model_lab_evaluations"),
                },
            },
        },
        "separation": {
            "stock_and_nba_data_pipelines": "separate",
            "shared_model_governance": True,
        },
    }