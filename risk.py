"""
Risk management module.

Two responsibilities:
  1. Derive concrete price levels (entry / stop loss / take profits) from
     the market snapshot, using ATR and support/resistance.
  2. Enforce the hard trading rules:
       - every setup MUST have a stop loss
       - Risk/Reward must be >= MIN_RISK_REWARD, else NO TRADE
       - conflicting timeframes => NO TRADE (checked in the analyzer)

The math is deliberately simple and transparent so every level is
explainable — no black boxes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from app.models import MarketData, Setup


@dataclass
class RiskLevels:
    entry_low: float
    entry_high: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: float
    risk_reward: float


def _fallback_atr(data: MarketData) -> float:
    """
    If the alert did not send ATR, approximate a sane distance.
    We use ~0.15% of price for gold as a conservative default.
    """
    if data.atr and data.atr > 0:
        return data.atr
    return round(data.current_price * 0.0015, 3)


def _entry_zone(data: MarketData, atr: float) -> tuple[float, float]:
    """
    Use the entry zone the alert provided, otherwise build a small band
    around the current price (a quarter-ATR on each side).
    """
    if data.entry_zone_low is not None and data.entry_zone_high is not None:
        low = min(data.entry_zone_low, data.entry_zone_high)
        high = max(data.entry_zone_low, data.entry_zone_high)
        return round(low, 3), round(high, 3)

    half_band = atr * 0.25
    return (
        round(data.current_price - half_band, 3),
        round(data.current_price + half_band, 3),
    )


def compute_levels(data: MarketData, direction: Setup) -> Optional[RiskLevels]:
    """
    Build entry/SL/TP for a BUY or SELL. Returns None for NO_TRADE.

    Stop loss is placed beyond structure (support for BUY, resistance for
    SELL) with an ATR buffer. Take profits are multiples of the risk
    distance so Risk/Reward is explicit: TP1 = 2R, TP2 = 3R.
    """
    if direction == Setup.NO_TRADE:
        return None

    atr = _fallback_atr(data)
    entry_low, entry_high = _entry_zone(data, atr)

    if direction == Setup.BUY:
        # Enter near the lower part of the zone.
        entry = entry_low
        # Stop below support (if given) or one ATR below entry.
        structural = data.support if data.support is not None else entry - atr
        stop_loss = round(min(structural, entry) - atr * 0.5, 3)
        risk = entry - stop_loss
        take_profit_1 = round(entry + risk * 2, 3)
        take_profit_2 = round(entry + risk * 3, 3)
    else:  # SELL
        entry = entry_high
        structural = data.resistance if data.resistance is not None else entry + atr
        stop_loss = round(max(structural, entry) + atr * 0.5, 3)
        risk = stop_loss - entry
        take_profit_1 = round(entry - risk * 2, 3)
        take_profit_2 = round(entry - risk * 3, 3)

    if risk <= 0:
        return None  # degenerate levels -> treat as no valid setup

    # Risk/Reward measured to the FIRST target (the conservative one).
    reward = abs(take_profit_1 - entry)
    risk_reward = round(reward / risk, 2)

    return RiskLevels(
        entry_low=entry_low,
        entry_high=entry_high,
        stop_loss=stop_loss,
        take_profit_1=take_profit_1,
        take_profit_2=take_profit_2,
        risk_reward=risk_reward,
    )


def passes_risk_rules(levels: Optional[RiskLevels], min_rr: float) -> bool:
    """Hard gate: must have levels, a real stop, and RR >= minimum."""
    if levels is None:
        return False
    if levels.stop_loss is None:
        return False
    return levels.risk_reward >= min_rr
