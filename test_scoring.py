"""Unit tests for the deterministic scoring + bias logic."""

from app.models import (
    Bias,
    MarketData,
    MarketStructure,
    PremiumDiscount,
    Setup,
    SetupQuality,
    Trend,
)
from app.trading.scoring import (
    determine_bias,
    determine_direction,
    quality_from_score,
    score_setup,
    timeframes_conflict,
)


def _bullish_data(**overrides) -> MarketData:
    base = dict(
        secret="x",
        current_price=3360.0,
        trend_d1=Trend.BULLISH,
        trend_h4=Trend.BULLISH,
        trend_h1=Trend.BULLISH,
        market_structure=MarketStructure.BOS,
        liquidity_sweep=True,
        fvg=True,
        order_block=True,
        premium_discount=PremiumDiscount.DISCOUNT,
        entry_confirmation=True,
    )
    base.update(overrides)
    return MarketData(**base)


def test_bias_bullish_majority():
    assert determine_bias(_bullish_data()) == Bias.BULLISH


def test_bias_neutral_when_mixed():
    data = _bullish_data(trend_h1=Trend.NEUTRAL, trend_h4=Trend.NEUTRAL)
    assert determine_bias(data) == Bias.NEUTRAL


def test_conflict_detected():
    data = _bullish_data(trend_h1=Trend.BEARISH)
    assert timeframes_conflict(data) is True


def test_direction_buy_in_discount():
    data = _bullish_data()
    bias = determine_bias(data)
    assert determine_direction(data, bias) == Setup.BUY


def test_no_trade_when_bullish_in_premium():
    data = _bullish_data(premium_discount=PremiumDiscount.PREMIUM)
    bias = determine_bias(data)
    assert determine_direction(data, bias) == Setup.NO_TRADE


def test_perfect_setup_scores_high():
    data = _bullish_data()
    bias = determine_bias(data)
    direction = determine_direction(data, bias)
    breakdown = score_setup(data, bias, direction, risk_reward=3.0)
    # 20 + 20 + 15 + 15 + 15 + 15 = 100
    assert breakdown.total == 100
    assert quality_from_score(breakdown.total) == SetupQuality.HIGH_QUALITY


def test_weak_setup_band():
    assert quality_from_score(65) == SetupQuality.WEAK
    assert quality_from_score(50) == SetupQuality.NO_TRADE
    assert quality_from_score(80) == SetupQuality.VALID
