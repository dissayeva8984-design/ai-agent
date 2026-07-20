"""
Data-access layer for signals.

The rest of the app never writes raw SQL — it calls these functions.
That keeps queries in one place and makes them easy to test/change.
All queries are parameterised ($1, $2, ...) to prevent SQL injection.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.database.db import get_pool
from app.models import AnalysisResult, MarketData, Setup


async def save_signal(
    data: MarketData,
    result: AnalysisResult,
    sent_to_telegram: bool,
) -> int:
    """Persist one analysis (tradeable or not) and return its row id."""
    pool = get_pool()
    row = await pool.fetchrow(
        """
        INSERT INTO signals (
            symbol, timeframe, bias, setup, quality, score, confidence,
            current_price, entry_low, entry_high, stop_loss,
            take_profit_1, take_profit_2, risk_reward,
            tradeable, sent_to_telegram,
            analysis, invalidation, breakdown, raw_payload
        ) VALUES (
            $1, $2, $3, $4, $5, $6, $7,
            $8, $9, $10, $11,
            $12, $13, $14,
            $15, $16,
            $17, $18, $19, $20
        )
        RETURNING id
        """,
        result.symbol,
        data.timeframe,
        result.bias.value,
        result.setup.value,
        result.quality.value,
        result.score,
        result.confidence,
        data.current_price,
        result.entry_low,
        result.entry_high,
        result.stop_loss,
        result.take_profit_1,
        result.take_profit_2,
        result.risk_reward,
        result.tradeable,
        sent_to_telegram,
        result.analysis,
        result.invalidation,
        json.dumps(result.breakdown.model_dump()),
        json.dumps(data.model_dump(mode="json")),
    )
    return int(row["id"])


async def get_last_tradeable_signal(
    symbol: str,
    setup: Setup,
) -> Optional[dict[str, Any]]:
    """
    Return the most recent tradeable signal for a symbol+direction.
    Used to prevent duplicate signals within the cooldown window.
    """
    pool = get_pool()
    row = await pool.fetchrow(
        """
        SELECT id, setup, created_at
        FROM signals
        WHERE symbol = $1 AND setup = $2 AND tradeable = TRUE
        ORDER BY created_at DESC
        LIMIT 1
        """,
        symbol,
        setup.value,
    )
    return dict(row) if row else None


async def has_recent_duplicate(
    symbol: str,
    setup: Setup,
    cooldown_minutes: int,
) -> bool:
    """
    True if we already sent a signal in the SAME direction within the
    cooldown window. Prevents spamming identical setups back-to-back.
    """
    if setup == Setup.NO_TRADE:
        return False

    last = await get_last_tradeable_signal(symbol, setup)
    if not last:
        return False

    created_at: datetime = last["created_at"]
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=cooldown_minutes)
    return created_at > cutoff


async def list_recent_signals(limit: int = 20) -> list[dict[str, Any]]:
    """Return recent signals (handy for a future dashboard or debugging)."""
    pool = get_pool()
    rows = await pool.fetch(
        """
        SELECT id, symbol, timeframe, bias, setup, quality, score,
               confidence, entry_low, entry_high, stop_loss,
               take_profit_1, take_profit_2, risk_reward,
               tradeable, sent_to_telegram, outcome, created_at
        FROM signals
        ORDER BY created_at DESC
        LIMIT $1
        """,
        limit,
    )
    return [dict(r) for r in rows]
