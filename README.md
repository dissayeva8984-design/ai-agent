# Gold Trading AI — XAUUSD AI Trading Analyst Agent

An AI trading **analyst** for XAUUSD (Gold). It receives structured market
data from TradingView, scores the setup with a transparent rule-based engine,
enforces strict risk management, and sends only **high-quality** trade
scenarios to Telegram.

> **Mode: ANALYSIS / PAPER TRADING only.**
> The agent never opens real trades. It analyzes the market and proposes
> scenarios for you to review. If there is no good setup, it honestly says
> `NO TRADE`.

---

## 1. Architecture

```
TradingView (Pine Script alert)
        │  webhook JSON
        ▼
FastAPI  /webhook/tradingview      (auth + validation)
        │
        ▼
Analyzer (ai_engine/analyzer.py)   (orchestrator)
   ├─ Scoring        (trading/scoring.py)        0–100 points
   ├─ RiskManager    (risk_management/risk.py)   SL / TP / RR
   └─ Narrative      (ai_engine/narrative.py)    human-readable text
        │
        ▼
Decision: BUY / SELL / NO TRADE
        │
   ┌────┴──────┐
   ▼           ▼
Telegram    PostgreSQL
(VALID+)    (always — audit + backtesting)
```

### How each component works
| Module | Responsibility |
|---|---|
| `app/config.py` | Loads/validates settings from `.env`. |
| `app/models.py` | Pydantic contracts: `MarketData` (input) & `AnalysisResult` (output). |
| `app/webhook/routes.py` | Auth, runs pipeline, dedup guard, saves, optional Telegram send. |
| `app/trading/scoring.py` | Bias, timeframe conflict, direction, 6-factor scoring. |
| `app/risk_management/risk.py` | Entry/SL/TP from ATR & structure, RR rule gate. |
| `app/ai_engine/analyzer.py` | Pure orchestration of the whole decision. |
| `app/ai_engine/narrative.py` | Writes the explanation (template by default, LLM optional). |
| `app/telegram/bot.py` | Formats and sends the signal message. |
| `app/database/` | Schema, asyncpg pool, and the signals repository. |
| `tradingview/xauusd_strategy.pine` | Feeds structured JSON alerts to the webhook. |

---

## 2. Scoring system

| Factor | Max points |
|---|---|
| Trend alignment (D1/H4/H1) | 20 |
| Market structure (BOS/CHOCH) | 20 |
| Liquidity confirmation (sweep) | 15 |
| Smart Money (FVG / Order Block) | 15 |
| Entry confirmation (M15/M5) | 15 |
| Risk / Reward | 15 |

| Score | Quality | Sent to Telegram? |
|---|---|---|
| 0–59 | `NO TRADE` | No |
| 60–74 | `WEAK SETUP` | No |
| 75–84 | `VALID SETUP` | Yes |
| 85–100 | `HIGH QUALITY SETUP` | Yes |

**Hard rules (any failure ⇒ `NO TRADE`):** every setup needs a Stop Loss,
Risk/Reward must be ≥ 1:2, conflicting timeframes are rejected, and duplicate
signals in the same direction are blocked during a cooldown window.

---

## 3. Installation

```bash
# 1. Clone / open the project
cd gold-trading-ai

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# then edit .env with your real values
```

### PostgreSQL
Create a database and put its URL in `.env` as `DATABASE_URL`.
The schema is created automatically on startup (`app/database/schema.sql`).

```bash
createdb gold_trading
# DATABASE_URL=postgresql://postgres:postgres@localhost:5432/gold_trading
```

---

## 4. Running

```bash
uvicorn app.main:app --reload --port 8000
```

Check it is alive:
```bash
curl http://localhost:8000/          # service status
curl http://localhost:8000/health    # healthcheck
```

For a public webhook URL during development, tunnel it:
```bash
# example with ngrok
ngrok http 8000
# use the https URL in TradingView
```

---

## 5. TradingView webhook setup

1. Open `tradingview/xauusd_strategy.pine` in the TradingView Pine Editor.
2. Change the **Webhook secret** input to match `WEBHOOK_SECRET` in your `.env`.
3. Add the indicator to an **XAUUSD** chart (15m recommended).
4. Create an **Alert**:
   - Condition: `XAUUSD AI Analyst` → *Any alert() function call*.
   - Notifications → **Webhook URL**: `https://YOUR_DOMAIN/webhook/tradingview`
   - Leave the message box empty (the script sends the JSON itself).
5. Save. TradingView will now POST structured data on qualifying bars.

> Webhook alerts require a TradingView paid plan.

---

## 6. Telegram Bot setup

1. In Telegram, talk to **@BotFather** → `/newbot` → copy the **token**.
2. Talk to **@userinfobot** to get your numeric **chat id**.
3. Put both in `.env`:
   ```
   TELEGRAM_BOT_TOKEN=123456789:AA...
   TELEGRAM_CHAT_ID=123456789
   ```
4. Send your bot any message once so it can message you back.

If Telegram is not configured, the agent still analyzes and stores signals —
it just skips sending.

---

## 7. Testing

Run the unit tests (no DB or network needed — pure logic):
```bash
pytest -q
```

Send a fake webhook to a running server:
```bash
curl -X POST http://localhost:8000/webhook/tradingview \
  -H "Content-Type: application/json" \
  -d @- <<'JSON'
{
  "secret": "change_me_to_a_long_random_string",
  "symbol": "XAUUSD",
  "timeframe": "15m",
  "current_price": 3360,
  "trend_d1": "bullish",
  "trend_h4": "bullish",
  "trend_h1": "bullish",
  "market_structure": "BOS",
  "liquidity_sweep": true,
  "fvg": true,
  "order_block": true,
  "premium_discount": "discount",
  "entry_confirmation": true,
  "rsi": 58,
  "atr": 10,
  "support": 3345,
  "resistance": 3390,
  "entry_zone_low": 3358,
  "entry_zone_high": 3362
}
JSON
```

Inspect recent analyses:
```bash
curl http://localhost:8000/webhook/signals?limit=10
```

### Example incoming webhook request
See the JSON above — that is exactly what the Pine Script sends.

### Example API response
```json
{
  "id": 1,
  "symbol": "XAUUSD",
  "bias": "BULLISH",
  "setup": "BUY",
  "quality": "HIGH QUALITY SETUP",
  "score": 100,
  "confidence": 100,
  "risk_reward": 2.0,
  "tradeable": true,
  "sent_to_telegram": true,
  "skipped_as_duplicate": false
}
```

### Example Telegram message
```
🚨 XAUUSD AI TRADE ANALYSIS

📊 Bias: BULLISH

🟢 Setup: BUY

📍 Entry: 3358.0–3362.0

🛑 Stop Loss: 3339.5

🎯 Take Profit 1: 3395.0

🎯 Take Profit 2: 3413.5

⚖️ Risk/Reward: 1:2.0

📈 Confidence: 100%

🧠 Analysis:

- Higher timeframe bias is BULLISH (D1=bullish, H4=bullish, H1=bullish)
- Break of Structure (BOS) confirms trend continuation
- Liquidity sweep detected before the move
- Fair Value Gap (FVG) present as an imbalance to fill
- Price reacting from an Order Block
- Price sits in the discount zone
- Lower timeframe (M5) entry confirmation received

⚠️ Invalidation:

If price closes below 3339.5, the setup is invalid.

— Analysis / paper trading only. Not financial advice.
```

---

## 8. Optional AI narrative
By default the analysis text is generated deterministically (no API key).
To have an LLM rephrase the *same facts* more naturally:
```
AI_ENABLED=true
AI_API_KEY=sk-...
AI_MODEL=gpt-4o-mini
```
The trading **decision** always stays rule-based — the LLM only changes wording.

---

## 9. Adding backtesting later
Every analysis is stored in the `signals` table with the raw payload and the
full score breakdown. The table already has `outcome`, `closed_price`, and
`closed_at` columns. To backtest:
1. Replay historical bars through `analyze()` (import it directly — it has no
   side effects).
2. Or query stored signals and evaluate them against subsequent price data,
   then fill in `outcome` to measure win rate, average RR, and score reliability.

---

## Disclaimer
This software is for educational and paper-trading analysis only. It is **not**
financial advice and provides **no** guarantee of results. Trading leveraged
instruments like gold carries substantial risk.
