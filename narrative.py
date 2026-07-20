"""
Narrative generator — the "AI writes the analysis" part of the hybrid.

By default (AI_ENABLED=false) it builds a clear, human-readable explanation
purely from the facts we already computed. No API key, fully deterministic.

If you later flip AI_ENABLED=true and add AI_API_KEY, `generate()` will call
an LLM to phrase the SAME facts more naturally. The trading DECISION never
comes from the LLM — only the wording — so behaviour stays predictable.
"""

from __future__ import annotations

from app.config import get_settings
from app.models import (
    AnalysisResult,
    Bias,
    MarketData,
    MarketStructure,
    Setup,
)


def build_reasons(data: MarketData, result_setup: Setup, bias: Bias) -> list[str]:
    """Collect the concrete, factual bullet points behind the decision."""
    reasons: list[str] = []

    # Trend context
    reasons.append(
        f"Higher timeframe bias is {bias.value} "
        f"(D1={data.trend_d1.value}, H4={data.trend_h4.value}, H1={data.trend_h1.value})"
    )

    if data.market_structure == MarketStructure.BOS:
        reasons.append("Break of Structure (BOS) confirms trend continuation")
    elif data.market_structure == MarketStructure.CHOCH:
        reasons.append("Change of Character (CHOCH) signals a possible shift")

    if data.liquidity_sweep:
        reasons.append("Liquidity sweep detected before the move")
    if data.fvg:
        reasons.append("Fair Value Gap (FVG) present as an imbalance to fill")
    if data.order_block:
        reasons.append("Price reacting from an Order Block")

    reasons.append(f"Price sits in the {data.premium_discount.value} zone")

    if data.entry_confirmation:
        reasons.append("Lower timeframe (M5) entry confirmation received")

    if data.rsi is not None:
        reasons.append(f"RSI at {data.rsi:.0f}")
    if data.ema_50 is not None and data.ema_200 is not None:
        rel = "above" if data.ema_50 > data.ema_200 else "below"
        reasons.append(f"EMA50 is {rel} EMA200 (momentum context)")

    return reasons


def _template_narrative(result: AnalysisResult) -> str:
    """Deterministic multi-line explanation from the reason bullets."""
    if result.setup == Setup.NO_TRADE:
        return (
            "No high-quality setup right now. The conditions did not line up "
            "well enough (score below threshold, weak confirmation, or "
            "insufficient Risk/Reward). Staying flat is the correct decision — "
            "it is better to skip than to force a weak trade."
        )
    header = f"{result.setup.value} setup on {result.symbol} ({result.quality.value})."
    bullets = "\n".join(f"- {r}" for r in result.reasons)
    return f"{header}\n{bullets}"


def build_invalidation(result: AnalysisResult) -> str:
    """One clear condition that kills the scenario."""
    if result.setup == Setup.BUY and result.stop_loss is not None:
        return f"If price closes below {result.stop_loss}, the setup is invalid."
    if result.setup == Setup.SELL and result.stop_loss is not None:
        return f"If price closes above {result.stop_loss}, the setup is invalid."
    return "Not applicable — no active trade scenario."


async def generate(data: MarketData, result: AnalysisResult) -> str:
    """
    Return the analysis text. Uses the template by default; optionally
    delegates phrasing to an LLM when configured.
    """
    settings = get_settings()
    template = _template_narrative(result)

    if not settings.ai_enabled or not settings.ai_api_key:
        return template

    # --- Optional LLM phrasing (facts fixed, only wording changes) ---
    try:
        return await _llm_narrative(settings, result, template)
    except Exception:
        # Never let the LLM break the pipeline — fall back to the template.
        return template


async def _llm_narrative(settings, result: AnalysisResult, template: str) -> str:
    """
    Minimal OpenAI-compatible Chat Completions call via httpx.
    Kept dependency-free so swapping providers is trivial.
    """
    import httpx

    prompt = (
        "You are a trading analyst assistant. Rewrite the following factual "
        "trade analysis into a concise, professional explanation. Do NOT change "
        "any numbers, do NOT add guarantees, do NOT invent facts. Keep it short.\n\n"
        f"Facts:\n{template}"
    )

    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.ai_api_key}"},
            json={
                "model": settings.ai_model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
            },
        )
        resp.raise_for_status()
        payload = resp.json()
        return payload["choices"][0]["message"]["content"].strip()
