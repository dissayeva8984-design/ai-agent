-- =========================================================
--  Gold Trading AI — database schema (PostgreSQL)
--  Run automatically on startup, or manually:
--    psql "$DATABASE_URL" -f app/database/schema.sql
-- =========================================================

-- Every analysis we run is stored here, whether it became a
-- tradeable signal or a NO TRADE. That full history is what
-- makes future backtesting possible.
CREATE TABLE IF NOT EXISTS signals (
    id              BIGSERIAL PRIMARY KEY,
    symbol          TEXT        NOT NULL,
    timeframe       TEXT        NOT NULL,

    bias            TEXT        NOT NULL,   -- BULLISH / BEARISH / NEUTRAL
    setup           TEXT        NOT NULL,   -- BUY / SELL / NO TRADE
    quality         TEXT        NOT NULL,   -- NO TRADE / WEAK / VALID / HIGH QUALITY
    score           INTEGER     NOT NULL,
    confidence      INTEGER     NOT NULL,

    current_price   NUMERIC(12, 3),
    entry_low       NUMERIC(12, 3),
    entry_high      NUMERIC(12, 3),
    stop_loss       NUMERIC(12, 3),
    take_profit_1   NUMERIC(12, 3),
    take_profit_2   NUMERIC(12, 3),
    risk_reward     NUMERIC(6, 2),

    tradeable       BOOLEAN     NOT NULL DEFAULT FALSE,  -- was it sent to Telegram?
    sent_to_telegram BOOLEAN    NOT NULL DEFAULT FALSE,

    analysis        TEXT,
    invalidation    TEXT,
    breakdown       JSONB,      -- per-factor score breakdown
    raw_payload     JSONB,      -- original TradingView payload (for audit / replay)

    -- Filled in later for backtesting: 'win' | 'loss' | 'breakeven' | NULL
    outcome         TEXT,
    closed_price    NUMERIC(12, 3),
    closed_at       TIMESTAMPTZ,

    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_signals_symbol_created
    ON signals (symbol, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_signals_tradeable
    ON signals (tradeable, created_at DESC);
