"""
Analyzer — the orchestrator that ties every module together.

Pipeline (all deterministic except optional narrative phrasing):

    MarketData
      -> determine bias           (scoring)
      -> reject if TFs conflict   (scoring)      => NO TRADE
      -> pick direction           (scoring)
      -> compute SL/TP/RR         (risk)
      -> enforce RR rule          (risk)         => NO TRADE if RR < min
      -> score the setup          (scoring)
      -> map score to quality     (scoring)
      -> decide tradeable         (score >= min & rules pass)
      -> write narrative          (narrative)
    -> AnalysisResult

The function is pure (no DB, no Telegram) so it is trivial to unit-test.
Side effects (saving, sending) live in the webhook layer.
"""

from __future__ import annotations

from app.config import get_settings
from app.models import (
    AnalysisResult,
    Bias,
    MarketData,
    ScoreBreakdown,
    Setup,
    SetupQuality,
)
from app.ai_engine import narrative
from app.risk_management.risk import compute_levels, passes_risk_rules
from app.trading.scoring import (
    determine_bias,
    determine_direction,
    quality_from_score,
    score_setup,
    timeframes_conflict,
)


def _no_trade(symbol: str, bias: Bias, breakdown: ScoreBreakdown, reason: str) -> AnalysisResult:
    """Build a standardized NO TRADE result with a short reason."""
    return AnalysisResult(
        symbol=symbol,
        bias=bias,
        setup=Setup.NO_TRADE,
        quality=SetupQuality.NO_TRADE,
        score=breakdown.total,
        breakdown=breakdown,
        confidence=breakdown.total,
        reasons=[reason],
        tradeable=False,
    )


async def analyze(data: MarketData) -> AnalysisResult:
    settings = get_settings()
    bias = determine_bias(data)
    empty = ScoreBreakdown()

    # Rule: conflicting higher timeframes => NO TRADE immediately.
    if timeframes_conflict(data):
        result = _no_trade(
            data.symbol, bias, empty,
            "Higher timeframes conflict — no clean directional edge.",
        )
        result.analysis = await narrative.generate(data, result)
        result.invalidation = "Not applicable — no active trade scenario."
        return result

    direction = determine_direction(data, bias)

    # No valid direction from bias/zone => NO TRADE.
    if direction == Setup.NO_TRADE:
        result = _no_trade(
            data.symbol, bias, empty,
            "No trend-aligned opportunity from the current value zone.",
        )
        result.analysis = await narrative.generate(data, result)
        result.invalidation = "Not applicable — no active trade scenario."
        return result

    # Derive price levels and enforce the Risk/Reward rule.
    levels = compute_levels(data, direction)
    if not passes_risk_rules(levels, settings.min_risk_reward):
        breakdown = score_setup(
            data, bias, direction,
            levels.risk_reward if levels else None,
        )
        result = _no_trade(
            data.symbol, bias, breakdown,
            f"Risk/Reward below {settings.min_risk_reward:.1f}:1 — skipped.",
        )
        result.analysis = await narrative.generate(data, result)
        result.invalidation = "Not applicable — no active trade scenario."
        return result

    # Score the full setup now that RR is known.
    breakdown = score_setup(data, bias, direction, levels.risk_reward)
    score = breakdown.total
    quality = quality_from_score(score)

    # Only VALID (75+) setups are tradeable and eligible for Telegram.
    tradeable = score >= settings.min_signal_score

    result = AnalysisResult(
        symbol=data.symbol,
        bias=bias,
        setup=direction if tradeable else Setup.NO_TRADE,
        quality=quality,
        score=score,
        breakdown=breakdown,
        entry_low=levels.entry_low,
        entry_high=levels.entry_high,
        stop_loss=levels.stop_loss,
        take_profit_1=levels.take_profit_1,
        take_profit_2=levels.take_profit_2,
        risk_reward=levels.risk_reward,
        confidence=score,
        tradeable=tradeable,
    )

    # Reasons + narrative + invalidation reflect the ACTUAL direction found.
    result.reasons = narrative.build_reasons(data, direction, bias)
    result.analysis = await narrative.generate(data, result)
    # Keep invalidation tied to the real direction even when we downgrade to NO TRADE.
    result.invalidation = _invalidation_for(direction, levels.stop_loss, tradeable)
    return result


def _invalidation_for(direction: Setup, stop_loss: float | None, tradeable: bool) -> str:
    if not tradeable or stop_loss is None:
        return (
            "Setup quality below the sending threshold — treated as NO TRADE "
            "for signalling purposes."
        )
    if direction == Setup.BUY:
        return f"If price closes below {stop_loss}, the setup is invalid."
    return f"If price closes above {stop_loss}, the setup is invalid."
