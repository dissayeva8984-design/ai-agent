"""
Webhook routes — the HTTP entry point for TradingView.

Flow of POST /webhook/tradingview:
  1. Validate the shared secret (auth).
  2. Run the deterministic analysis pipeline.
  3. Decide whether to send to Telegram:
       - must be tradeable (score >= threshold, rules passed)
       - must NOT be a duplicate within the cooldown window
  4. Persist EVERY analysis to PostgreSQL (for backtesting later).
  5. Return a compact JSON summary (handy for TradingView logs / debugging).
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.ai_engine.analyzer import analyze
from app.config import get_settings
from app.database import repository
from app.models import MarketData, Setup
from app.telegram.bot import send_signal

router = APIRouter(prefix="/webhook", tags=["webhook"])


@router.post("/tradingview")
async def tradingview_webhook(data: MarketData) -> dict:
    settings = get_settings()

    # 1) Authenticate the webhook.
    if data.secret != settings.webhook_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook secret.",
        )

    # 2) Analyze (pure, deterministic).
    result = await analyze(data)

    # 3) Decide on delivery.
    sent = False
    duplicate = False
    if result.tradeable and result.setup != Setup.NO_TRADE:
        duplicate = await repository.has_recent_duplicate(
            symbol=result.symbol,
            setup=result.setup,
            cooldown_minutes=settings.signal_cooldown_minutes,
        )
        if not duplicate:
            sent = await send_signal(result)

    # 4) Always store the analysis for the audit trail / backtesting.
    signal_id = await repository.save_signal(data, result, sent_to_telegram=sent)

    # 5) Compact response.
    return {
        "id": signal_id,
        "symbol": result.symbol,
        "bias": result.bias.value,
        "setup": result.setup.value,
        "quality": result.quality.value,
        "score": result.score,
        "confidence": result.confidence,
        "risk_reward": result.risk_reward,
        "tradeable": result.tradeable,
        "sent_to_telegram": sent,
        "skipped_as_duplicate": duplicate,
    }


@router.get("/signals")
async def recent_signals(limit: int = 20) -> dict:
    """Read-only helper to inspect recent analyses (debug / future dashboard)."""
    signals = await repository.list_recent_signals(limit=limit)
    return {"count": len(signals), "signals": signals}
