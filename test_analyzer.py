"""
End-to-end tests of the analysis pipeline (no DB / no network).

`analyze()` is async and pure, so we can await it directly with
pytest-asyncio and assert on the resulting AnalysisResult.
"""

import pytest

from app.ai_engine.analyzer import analyze
from app.models import (
    MarketData,
    MarketStructure,
    PremiumDiscount,
    Setup,
    Trend,
)

pytestmark = pytest.mark.asyncio


def _strong_buy(**overrides) -> MarketData:
    base = dict(
        secret="x",
        current_price=3360.0,
        atr=10.0,
        support=3345.0,
        resistance=3390.0,
        entry_zone_low=3358.0,
        entry_zone_high=3362.0,
        trend_d1=Trend.BULLISH,
        trend_h4=Trend.BULLISH,
        trend_h1=Trend.BULLISH,
        market_structure=MarketStructure.BOS,
        liquidity_sweep=True,
        fvg=True,
        order_block=True,
        premium_discount=PremiumDiscount.DISCOUNT,
        entry_confirmation=True,
        rsi=58.0,
    )
    base.update(overrides)
    return MarketData(**base)


async def test_strong_setup_is_tradeable_buy():
    result = await analyze(_strong_buy())
    assert result.setup == Setup.BUY
    assert result.tradeable is True
    assert result.score >= 75
    assert result.stop_loss is not None
    assert result.risk_reward >= 2.0
    assert "below" in result.invalidation.lower()


async def test_conflicting_timeframes_is_no_trade():
    result = await analyze(_strong_buy(trend_h1=Trend.BEARISH))
    assert result.setup == Setup.NO_TRADE
    assert result.tradeable is False


async def test_weak_setup_not_tradeable():
    # Strip most confirmations -> score drops below threshold.
    result = await analyze(
        _strong_buy(
            market_structure=MarketStructure.NONE,
            liquidity_sweep=False,
            fvg=False,
            order_block=False,
            entry_confirmation=False,
        )
    )
    assert result.tradeable is False
    assert result.setup == Setup.NO_TRADE


async def test_premium_zone_blocks_buy():
    result = await analyze(_strong_buy(premium_discount=PremiumDiscount.PREMIUM))
    assert result.setup == Setup.NO_TRADE
