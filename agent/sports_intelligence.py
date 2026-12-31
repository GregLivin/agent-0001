from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException

from agent.config import settings
from agent.database import get_connection

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/sports", tags=["NBA Sports Intelligence"])

ODDS_URL = "https://oddslink.app/v1/sports/nba/odds"
REQUEST_TIMEOUT = 20.0


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def initialize_sports_intelligence() -> None:
    """Create NBA-only tables. Existing stock tables are not modified."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sports_fixtures (
                fixture_id TEXT PRIMARY KEY,
                home_team TEXT,
                away_team TEXT,
                commence_time TEXT,
                is_live INTEGER,
                payload_json TEXT NOT NULL,
                provider TEXT NOT NULL,
                retrieved_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sports_provider_status (
                provider TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                last_checked TEXT,
                http_status INTEGER,
                safe_message TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sports_predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fixture_id TEXT,
                market_type TEXT NOT NULL,
                model_name TEXT,
                model_version TEXT,
                mode TEXT NOT NULL DEFAULT 'shadow',
                prediction_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sports_model_registry (
                model_name TEXT NOT NULL,
                model_version TEXT NOT NULL,
                category TEXT NOT NULL,
                mode TEXT NOT NULL DEFAULT 'shadow',
                status TEXT NOT NULL,
                metrics_json TEXT,
                created_at TEXT NOT NULL,
                PRIMARY KEY (model_name, model_version)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sports_outcomes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fixture_id TEXT NOT NULL,
                outcome_json TEXT NOT NULL,
                source TEXT NOT NULL,
                recorded_at TEXT NOT NULL
            )
        """)
        conn.commit()


def _key() -> str:
    return (getattr(settings, "oddslink_api_key", "") or "").strip()


def _safe_error(response: httpx.Response) -> str:
    try:
        body = response.json()
        error = body.get("error", {}) if isinstance(body, dict) else {}
        code = error.get("code", "")
        message = error.get("message", "")
        # Never return response headers or request secrets.
        return f"{code}: {message}".strip(": ")[:240] or "Provider returned an error."
    except Exception:
        return f"Provider returned HTTP {response.status_code}."


def _save_provider_status(status: str, http_status: int | None, message: str) -> None:
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO sports_provider_status
                (provider, status, last_checked, http_status, safe_message)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(provider) DO UPDATE SET
                status=excluded.status,
                last_checked=excluded.last_checked,
                http_status=excluded.http_status,
                safe_message=excluded.safe_message
        """, ("OddsLink", status, utc_now(), http_status, message[:240]))
        conn.commit()


@router.get("/status")
def sports_status() -> dict[str, Any]:
    with get_connection() as conn:
        row = conn.execute("""
            SELECT status, last_checked, http_status, safe_message
            FROM sports_provider_status WHERE provider='OddsLink'
        """).fetchone()

    configured = bool(_key())
    return {
        "module": "NBA Sports Intelligence",
        "provider": "OddsLink",
        "key_configured": configured,
        "provider_status": row["status"] if row else (
            "configured_not_tested" if configured else "not_configured"
        ),
        "last_checked": row["last_checked"] if row else None,
        "http_status": row["http_status"] if row else None,
        "message": row["safe_message"] if row else (
            "Ready for a manual provider check." if configured
            else "OddsLink API key is not configured."
        ),
        "capabilities": {
            "prematch_moneyline": "available_to_request",
            "prematch_spreads": "available_to_request",
            "prematch_totals": "available_to_request",
            "live_odds": "plan_dependent",
            "player_props": "plan_dependent",
            "historical_odds": "plan_dependent"
        },
        "prediction_status": "WAIT: verified training data is not yet established"
    }


@router.post("/sync")
async def sync_odds() -> dict[str, Any]:
    """Manual odds refresh. This endpoint does not place bets."""
    api_key = _key()
    if not api_key:
        raise HTTPException(status_code=503, detail="OddsLink key is not configured.")

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.get(
                ODDS_URL,
                params={"markets": "h2h,spreads,totals"},
                headers={"X-API-Key": api_key},
            )

        if response.status_code != 200:
            safe_message = _safe_error(response)
            _save_provider_status("error", response.status_code, safe_message)
            raise HTTPException(
                status_code=502,
                detail=f"OddsLink request failed: {safe_message}"
            )

        data = response.json()
        if isinstance(data, dict):
            fixtures = data.get("data", data.get("events", []))
        elif isinstance(data, list):
            fixtures = data
        else:
            fixtures = []

        if not isinstance(fixtures, list):
            _save_provider_status("invalid_response", 200, "Unexpected fixture response format.")
            raise HTTPException(status_code=502, detail="Unexpected OddsLink response format.")

        retrieved = utc_now()
        saved = 0
        skipped = 0

        with get_connection() as conn:
            for fixture in fixtures:
                if not isinstance(fixture, dict):
                    skipped += 1
                    continue

                fixture_id = fixture.get("id")
                if fixture_id is None:
                    skipped += 1
                    continue

                # Keep provider data intact. Do not invent missing timestamps or prices.
                conn.execute("""
                    INSERT INTO sports_fixtures
                        (fixture_id, home_team, away_team, commence_time,
                         is_live, payload_json, provider, retrieved_at)
                    VALUES (?, ?, ?, ?, ?, ?, 'OddsLink', ?)
                    ON CONFLICT(fixture_id) DO UPDATE SET
                        home_team=excluded.home_team,
                        away_team=excluded.away_team,
                        commence_time=excluded.commence_time,
                        is_live=excluded.is_live,
                        payload_json=excluded.payload_json,
                        provider=excluded.provider,
                        retrieved_at=excluded.retrieved_at
                """, (
                    str(fixture_id),
                    fixture.get("home_team"),
                    fixture.get("away_team"),
                    fixture.get("commence_time"),
                    int(bool(fixture.get("is_live", False))),
                    json.dumps(fixture, separators=(",", ":")),
                    retrieved
                ))
                saved += 1
            conn.commit()

        _save_provider_status("connected", 200, f"Retrieved {saved} fixtures; skipped {skipped} invalid rows.")
        return {
            "provider": "OddsLink",
            "status": "success",
            "fixtures_saved": saved,
            "invalid_rows_skipped": skipped,
            "retrieved_at": retrieved,
            "message": "Odds data stored. This is source data, not a Buddy prediction."
        }

    except HTTPException:
        raise
    except httpx.TimeoutException:
        _save_provider_status("timeout", None, "OddsLink request timed out.")
        raise HTTPException(status_code=504, detail="OddsLink request timed out.")
    except httpx.HTTPError:
        logger.exception("OddsLink network request failed.")
        _save_provider_status("connection_error", None, "Could not connect to OddsLink.")
        raise HTTPException(status_code=502, detail="Could not connect to OddsLink.")
    except Exception:
        logger.exception("NBA odds synchronization failed.")
        _save_provider_status("error", None, "Unexpected synchronization error.")
        raise HTTPException(status_code=500, detail="NBA synchronization failed.")


@router.get("/games")
def list_games(limit: int = 100) -> dict[str, Any]:
    limit = max(1, min(limit, 250))
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT fixture_id, home_team, away_team, commence_time,
                   is_live, payload_json, provider, retrieved_at
            FROM sports_fixtures
            ORDER BY commence_time ASC
            LIMIT ?
        """, (limit,)).fetchall()

    games = []
    for row in rows:
        try:
            payload = json.loads(row["payload_json"])
        except (TypeError, json.JSONDecodeError):
            payload = {}

        games.append({
            "fixture_id": row["fixture_id"],
            "home_team": row["home_team"],
            "away_team": row["away_team"],
            "commence_time": row["commence_time"],
            "is_live": bool(row["is_live"]),
            "provider": row["provider"],
            "retrieved_at": row["retrieved_at"],
            "bookmakers": payload.get("bookmakers", [])
        })

    return {"count": len(games), "games": games}


@router.get("/intelligence")
def intelligence_status() -> dict[str, Any]:
    """These are capability states, not fabricated model predictions."""
    return {
        "mode": "research_only",
        "categories": [
            {
                "name": "Game winners and moneylines",
                "status": "WAIT",
                "reason": "Verified historical training and validation data required."
            },
            {
                "name": "Point spreads and game totals",
                "status": "WAIT",
                "reason": "Verified historical training and validation data required."
            },
            {
                "name": "Player statistics and props",
                "status": "WAIT",
                "reason": "Verified player-level data and eligible provider plan required."
            },
            {
                "name": "Advanced matchup analysis",
                "status": "WAIT",
                "reason": "Verified team, player, injury and matchup data required."
            }
        ],
        "model_governance": {
            "new_models": "shadow_only",
            "production_replacement": "founder_approval_required",
            "bet_placement": "disabled",
            "real_money_transactions": "disabled"
        }
    }
