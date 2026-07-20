"""Unit tests for the risk management math and rules."""

from app.models import MarketData, PremiumDiscount, Setup, Trend
from app.risk_management.risk import compute_levels, passes_risk_rules


def _data(**overrides) -> MarketData:
    base = dict(
        secret="x",
        current_price=3360.0,
        atr=10.0,
        support=3345.0,
        resistance=3380.0,
        entry_zone_low=3358.0,
        entry_zone_high=3362.0,
        premium_discount=PremiumDiscount.DISCOUNT,
        trend_d1=Trend.BULLISH,
        trend_h4=Trend.BULLISH,
        trend_h1=Trend.BULLISH,
    )
    base.update(overrides)
    return MarketData(**base)


def test_buy_levels_are_ordered():
    levels = compute_levels(_data(), Setup.BUY)
    assert levels is not None
    # For a BUY: SL < entry < TP1 < TP2
    assert levels.stop_loss < levels.entry_low
    assert levels.take_profit_1 < levels.take_profit_2
    assert levels.take_profit_1 > levels.entry_low


def test_sell_levels_are_ordered():
    data = _data(
        premium_discount=PremiumDiscount.PREMIUM,
        trend_d1=Trend.BEARISH,
        trend_h4=Trend.BEARISH,
        trend_h1=Trend.BEARISH,
    )
    levels = compute_levels(data, Setup.SELL)
    assert levels is not None
    # For a SELL: SL > entry > TP1 > TP2
    assert levels.stop_loss > levels.entry_high
    assert levels.take_profit_1 > levels.take_profit_2


def test_rr_is_at_least_two_by_construction():
    # TP1 is placed at 2R, so RR to TP1 should be ~2.0.
    levels = compute_levels(_data(), Setup.BUY)
    assert levels is not None
    assert levels.risk_reward >= 2.0


def test_no_trade_returns_none():
    assert compute_levels(_data(), Setup.NO_TRADE) is None


def test_risk_rule_gate():
    levels = compute_levels(_data(), Setup.BUY)
    assert passes_risk_rules(levels, min_rr=2.0) is True
    assert passes_risk_rules(levels, min_rr=5.0) is False
    assert passes_risk_rules(None, min_rr=2.0) is False
