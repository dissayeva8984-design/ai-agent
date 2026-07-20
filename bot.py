"""
Telegram delivery.

Two jobs:
  1. format_signal() -> render an AnalysisResult into the exact message
     layout requested (emojis, bias, entry, SL, TP, RR, confidence, etc.).
  2. send_signal()   -> POST that message to the Telegram Bot API.

We use plain httpx (no telegram SDK) to stay lightweight and async.
If Telegram is not configured, sending is skipped gracefully.
"""

from __future__ import annotations

import httpx

from app.config import get_settings
from app.models import AnalysisResult, Bias, Setup

_BIAS_ICON = {
    Bias.BULLISH: "📊",
    Bias.BEARISH: "📊",
    Bias.NEUTRAL: "📊",
}

_SETUP_ICON = {
    Setup.BUY: "🟢",
    Setup.SELL: "🔴",
    Setup.NO_TRADE: "⚪",
}


def format_signal(result: AnalysisResult) -> str:
    """Build the human-facing Telegram message."""
    setup_icon = _SETUP_ICON.get(result.setup, "⚪")

    lines = [
        "🚨 XAUUSD AI TRADE ANALYSIS",
        "",
        f"📊 Bias: {result.bias.value}",
        "",
        f"{setup_icon} Setup: {result.setup.value}",
    ]

    if result.setup != Setup.NO_TRADE:
        lines += [
            "",
            f"📍 Entry: {result.entry_low}–{result.entry_high}",
            "",
            f"🛑 Stop Loss: {result.stop_loss}",
            "",
            f"🎯 Take Profit 1: {result.take_profit_1}",
            "",
            f"🎯 Take Profit 2: {result.take_profit_2}",
            "",
            f"⚖️ Risk/Reward: 1:{result.risk_reward}",
        ]

    lines += [
        "",
        f"📈 Confidence: {result.confidence}%",
        "",
        "🧠 Analysis:",
        "",
    ]
    lines += [f"- {r}" for r in result.reasons] or [result.analysis]

    lines += [
        "",
        "⚠️ Invalidation:",
        "",
        result.invalidation,
        "",
        "— Analysis / paper trading only. Not financial advice.",
    ]

    return "\n".join(lines)


async def send_signal(result: AnalysisResult) -> bool:
    """
    Send the formatted signal to the configured chat.
    Returns True if Telegram accepted the message, False otherwise.
    """
    settings = get_settings()
    if not settings.telegram_configured:
        # No credentials -> skip silently (useful for local testing).
        return False

    text = format_signal(result)
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                url,
                json={
                    "chat_id": settings.telegram_chat_id,
                    "text": text,
                    "disable_web_page_preview": True,
                },
            )
            resp.raise_for_status()
            return True
    except Exception:
        # Delivery failures must never crash the webhook.
        return False
