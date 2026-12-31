import re
from datetime import datetime, timezone
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException

from agent.config import settings

router = APIRouter(prefix="/api/market", tags=["market-data"])

FINNHUB_QUOTE_URL = "https://finnhub.io/api/v1/quote"


@router.get("/status")
async def market_data_status() -> dict[str, Any]:
    return {
        "provider": "Finnhub",
        "configured": bool(settings.finnhub_api_key.strip()),
        "mode": "REST quote snapshots",
        "trading_enabled": False,
    }


@router.get("/quote/{symbol}")
async def get_market_quote(symbol: str) -> dict[str, Any]:
    normalized_symbol = symbol.strip().upper()

    if not re.fullmatch(r"[A-Z0-9.\-]{1,20}", normalized_symbol):
        raise HTTPException(status_code=400, detail="Invalid stock symbol")

    api_key = settings.finnhub_api_key.strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Finnhub is not configured. Add FINNHUB_API_KEY to the backend .env file.",
        )

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.get(
                FINNHUB_QUOTE_URL,
                params={"symbol": normalized_symbol},
                headers={"X-Finnhub-Token": api_key},
            )

        if response.status_code == 401:
            raise HTTPException(
                status_code=502,
                detail="Finnhub rejected the API key. Check the key in the backend .env file.",
            )

        if response.status_code == 429:
            raise HTTPException(
                status_code=503,
                detail="Finnhub rate limit reached. Wait before requesting another quote.",
            )

        if response.status_code >= 400:
            raise HTTPException(
                status_code=502,
                detail=f"Finnhub returned HTTP {response.status_code}.",
            )

        data = response.json()

    except HTTPException:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve a valid quote from Finnhub.",
        ) from exc

    if not isinstance(data, dict):
        raise HTTPException(status_code=502, detail="Unexpected Finnhub response.")

    try:
        current_price = float(data["c"])
        quote_timestamp = int(data["t"])
        if quote_timestamp <= 0:
            raise ValueError("Missing quote timestamp")

        quote_time = datetime.fromtimestamp(
            quote_timestamp, tz=timezone.utc
        ).isoformat()

        return {
            "provider": "Finnhub",
            "symbol": normalized_symbol,
            "currency": "USD",
            "current_price": current_price,
            "change": float(data["d"]),
            "change_percent": float(data["dp"]),
            "high": float(data["h"]),
            "low": float(data["l"]),
            "open": float(data["o"]),
            "previous_close": float(data["pc"]),
            "quote_timestamp": quote_timestamp,
            "quote_time_utc": quote_time,
            "trading_enabled": False,
        }
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Finnhub did not return a complete, usable quote for this symbol.",
        ) from exc
