"""
Setup scoring system + bias/direction logic.

Points (max 100):
    Trend alignment    -> 20
    Market structure   -> 20
    Liquidity          -> 15
    FVG / Order Block  -> 15
    Entry confirmation -> 15
    Risk/Reward        -> 15

Quality bands:
    0-59   -> NO TRADE
    60-74  -> WEAK SETUP     (not sent to Telegram)
    75-84  -> VALID SETUP
    85-100 -> HIGH QUALITY SETUP

All rules are deterministic — the same input always yields the same score,
which is exactly what we want for a trustworthy, testable agent.
"""

from __future__ import annotations

from app.models import (
    Bias,
    MarketData,
    MarketStructure,
    PremiumDiscount,
    ScoreBreakdown,
    Setup,
    SetupQuality,
    Trend,
)


def determine_bias(data: MarketData) -> Bias:
    """
    Overall bias from the three higher timeframes.
    Majority vote: D1 + H4 + H1. Ties / mixed => NEUTRAL.
    """
    trends = [data.trend_d1, data.trend_h4, data.trend_h1]
    bulls = trends.count(Trend.BULLISH)
    bears = trends.count(Trend.BEARISH)

    if bulls >= 2 and bears == 0:
        return Bias.BULLISH
    if bears >= 2 and bulls == 0:
        return Bias.BEARISH
    return Bias.NEUTRAL


def timeframes_conflict(data: MarketData) -> bool:
    """
    True when higher timeframes openly disagree (one bull + one bear).
    Rule: conflicting timeframes => NO TRADE.
    """
    trends = [data.trend_d1, data.trend_h4, data.trend_h1]
    return Trend.BULLISH in trends and Trend.BEARISH in trends


def determine_direction(data: MarketData, bias: Bias) -> Setup:
    """
    Translate bias + zone into a trade direction.

    We only go WITH the trend and only from the right side of value:
      - BULLISH bias + discount zone  -> BUY
      - BEARISH bias + premium zone   -> SELL
    Anything else is NO TRADE (we would rather skip).
    """
    if bias == Bias.BULLISH and data.premium_discount != PremiumDiscount.PREMIUM:
        return Setup.BUY
    if bias == Bias.BEARISH and data.premium_discount != PremiumDiscount.DISCOUNT:
        return Setup.SELL
    return Setup.NO_TRADE


def score_setup(
    data: MarketData,
    bias: Bias,
    direction: Setup,
    risk_reward: float | None,
) -> ScoreBreakdown:
    """Compute the explainable per-factor breakdown."""
    b = ScoreBreakdown()

    # --- Trend alignment (20) ---
    trends = [data.trend_d1, data.trend_h4, data.trend_h1]
    aligned_target = Trend.BULLISH if bias == Bias.BULLISH else Trend.BEARISH
    aligned = trends.count(aligned_target)
    if aligned == 3:
        b.trend_alignment = 20
    elif aligned == 2:
        b.trend_alignment = 12

    # --- Market structure (20) ---
    if data.market_structure == MarketStructure.BOS:
        b.market_structure = 20      # continuation in trend direction
    elif data.market_structure == MarketStructure.CHOCH:
        b.market_structure = 12      # early reversal, less confirmed

    # --- Liquidity confirmation (15) ---
    if data.liquidity_sweep:
        b.liquidity = 15

    # --- Smart Money: FVG / Order Block (15) ---
    if data.fvg and data.order_block:
        b.smart_money = 15
    elif data.fvg or data.order_block:
        b.smart_money = 8

    # --- Entry confirmation (15) ---
    # Confirmed trigger + being in the correct value zone.
    zone_ok = (
        (direction == Setup.BUY and data.premium_discount == PremiumDiscount.DISCOUNT)
        or (direction == Setup.SELL and data.premium_discount == PremiumDiscount.PREMIUM)
    )
    if data.entry_confirmation and zone_ok:
        b.entry_confirmation = 15
    elif data.entry_confirmation or zone_ok:
        b.entry_confirmation = 8

    # --- Risk/Reward (15) ---
    if risk_reward is not None:
        if risk_reward >= 3:
            b.risk_reward = 15
        elif risk_reward >= 2:
            b.risk_reward = 10
        # below 2 stays 0 (and the risk gate will force NO TRADE)

    return b


def quality_from_score(score: int) -> SetupQuality:
    if score >= 85:
        return SetupQuality.HIGH_QUALITY
    if score >= 75:
        return SetupQuality.VALID
    if score >= 60:
        return SetupQuality.WEAK
    return SetupQuality.NO_TRADE
