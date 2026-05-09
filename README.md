# SWARM TERMINAL

**AI Multi-Agent Market Intelligence Platform**

> Bloomberg Terminal × Polymarket × Swarm AI × Institutional Quant Intelligence

---

## What is SWARM TERMINAL?

SWARM TERMINAL is a production-grade, real-time market intelligence platform that:

- **Ingests** live market data from Binance, CoinGecko, Polymarket, RSS news, and Reddit
- **Coordinates** 7+ specialized AI agents running in parallel
- **Simulates** future market scenarios using Monte Carlo methods
- **Generates** explainable probabilistic signals (BUY / SELL / HOLD / WAIT)
- **Executes** paper trades only — no real funds ever touched
- **Displays** everything in a cinematic institutional dashboard

> ⚠️ **NOT financial advice.** PAPER TRADING ONLY. All signals are probabilistic estimates for educational/research purposes.

---

## Architecture

```
DATA SOURCES          DATA COLLECTORS         NORMALIZATION
  Binance     ──►  BinanceCollector    ──►
  CoinGecko   ──►  CoinGeckoCollector  ──►   PostgreSQL
  Polymarket  ──►  PolymarketAgent     ──►   TimescaleDB
  RSS / News  ──►  NewsCollector       ──►
  Reddit      ──►  RedditCollector     ──►
       │
       ▼
MULTI-AGENT ENGINE (asyncio parallel)
  ┌─────────────────────────────────────────────┐
  │  TechnicalAnalysisAgent  (RSI, MACD, EMA)   │
  │  OrderFlowAgent          (orderbook, spread) │
  │  SentimentAgent          (Reddit, Fear/Greed)│
  │  NewsAgent               (RSS, macro events) │
  │  VolatilityAgent         (regime detection)  │
  │  PolymarketAgent         (prediction markets)│
  │  RiskAgent               (drawdown, exposure)│
  │         ↓                                    │
  │  SupervisorAgent         (weighted consensus)│
  └─────────────────────────────────────────────┘
       │
       ▼
SIGNAL ENGINE → SIMULATION ENGINE → PAPER TRADING
       │
       ▼
REALTIME DASHBOARD (Next.js + WebSockets)
```

---

## Tech Stack

### Backend
- **Python 3.11+** — FastAPI, asyncio, Pydantic v2
- **PostgreSQL + TimescaleDB** — time-series storage
- **Redis + Celery** — task queue, caching
- **LangGraph + LangChain** — agent orchestration
- **pandas, numpy, scipy** — quantitative analysis

### Frontend
- **Next.js 14** — React Server Components
- **TailwindCSS** — utility-first styling
- **Framer Motion** — smooth animations
- **ReactFlow** — swarm intelligence graph
- **Lightweight Charts** — TradingView-style charts
- **Recharts** — simulation visualizations
- **Zustand** — state management

---

## Quick Start

### Prerequisites
- Docker & Docker Compose v2
- (Optional) API keys for enhanced data

### 1. Clone and Configure

```bash
git clone <repo-url>
cd swarm-terminal

cp .env.example .env
# Edit .env — add your API keys (all optional, works without)
```

### 2. Start Everything

```bash
./scripts/start.sh
```

Or manually:

```bash
docker compose up --build
```

### 3. Access

| Service | URL |
|---------|-----|
| Dashboard | http://localhost:3000 |
| API Docs | http://localhost:8000/api/docs |
| API | http://localhost:8000 |

---

## Environment Variables

See `.env.example` for full configuration. Key variables:

```bash
# Required for AI analysis (one of these)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Exchange data (optional — falls back to public APIs)
BINANCE_API_KEY=
BINANCE_SECRET=

# Market data (optional free tiers available)
COINGECKO_API_KEY=
POLYMARKET_API_KEY=

# Reddit sentiment (optional)
REDDIT_CLIENT_ID=
REDDIT_CLIENT_SECRET=

# Paper trading config
PAPER_TRADING_INITIAL_BALANCE=100000
MAX_POSITION_SIZE_PCT=0.10
MAX_DAILY_DRAWDOWN_PCT=0.05
```

---

## Project Structure

```
swarm-terminal/
├── apps/
│   ├── api/                    # FastAPI backend
│   │   ├── app/
│   │   │   ├── main.py         # FastAPI app
│   │   │   ├── config.py       # Settings
│   │   │   ├── models/         # SQLAlchemy ORM models
│   │   │   ├── schemas/        # Pydantic schemas
│   │   │   ├── routers/        # API endpoints
│   │   │   ├── services/       # Business logic
│   │   │   ├── tasks/          # Celery tasks
│   │   │   └── websockets/     # WebSocket layer
│   │   └── requirements.txt
│   ├── dashboard/              # Next.js frontend
│   │   └── src/
│   │       ├── app/            # Next.js app router
│   │       ├── components/     # React components
│   │       ├── hooks/          # Custom hooks
│   │       ├── store/          # Zustand state
│   │       └── types/          # TypeScript types
│   └── workers/                # Celery workers
├── core/
│   ├── agents/                 # AI agents
│   │   ├── base.py
│   │   ├── technical.py        # RSI, MACD, EMA
│   │   ├── orderflow.py        # Orderbook analysis
│   │   ├── sentiment.py        # Reddit, Fear/Greed
│   │   ├── news.py             # RSS, macro events
│   │   ├── volatility.py       # Vol regime detection
│   │   ├── polymarket.py       # Prediction markets
│   │   ├── risk.py             # Risk controls
│   │   └── supervisor.py       # Consensus aggregation
│   ├── data/                   # Data collectors
│   │   ├── binance_collector.py
│   │   ├── coingecko_collector.py
│   │   ├── polymarket_collector.py
│   │   ├── news_collector.py
│   │   └── reddit_collector.py
│   ├── simulation/             # Monte Carlo engine
│   │   └── monte_carlo.py
│   ├── execution/              # Paper trading
│   │   └── paper_trader.py
│   ├── signals/                # Signal aggregation
│   └── risk/                   # Risk management
├── infra/
│   ├── postgres/init.sql       # DB schema
│   ├── redis/
│   └── nginx/nginx.conf
├── configs/
├── scripts/start.sh
├── docker-compose.yml
└── .env.example
```

---

## Agent Output Format

Every agent returns a standardized output:

```json
{
  "agent": "TechnicalAnalysisAgent",
  "signal": "BUY",
  "confidence": 0.73,
  "score": 0.73,
  "reasoning": "RSI=28.3 (oversold), MACD bullish crossover, EMA20 above EMA50. Volume surge detected. Volatility: 1.2%.",
  "risk_level": "LOW",
  "timestamp": "2025-05-09T10:00:00",
  "supporting_data": {
    "rsi": 28.3,
    "macd_histogram": 0.000234,
    "ema20": 2341.5,
    "volume_surge": true
  }
}
```

---

## Signal Weighting

```
FinalScore =
  Technical   × 0.20
+ OrderFlow   × 0.20
+ Polymarket  × 0.20
+ Sentiment   × 0.15
+ News        × 0.15
+ Risk        × 0.10
```

Configurable via environment variables.

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/market/assets` | List tracked assets |
| GET | `/api/v1/market/candles/{symbol}` | OHLCV candles |
| GET | `/api/v1/market/ticker/{symbol}` | Current ticker |
| POST | `/api/v1/agents/analyze/{symbol}` | Trigger swarm analysis |
| GET | `/api/v1/agents/consensus/{symbol}` | Latest consensus signal |
| GET | `/api/v1/agents/reasoning/{symbol}` | Agent reasoning history |
| GET | `/api/v1/trading/portfolio` | Portfolio stats |
| GET | `/api/v1/trading/positions` | Open positions |
| GET | `/api/v1/trading/pnl-history` | PnL history |
| POST | `/api/v1/simulation/run/{symbol}` | Run Monte Carlo |
| GET | `/api/v1/news/feed` | News feed |
| GET | `/api/v1/news/sentiment/{symbol}` | Sentiment data |
| WS | `/ws/{topic}` | Real-time stream |

---

## WebSocket Topics

| Topic | Events |
|-------|--------|
| `global` | All events |
| `agents` | Swarm consensus, agent outputs |
| `signals` | Signal updates |
| `news` | News and sentiment |
| `portfolio` | Portfolio updates |

---

## Risk Controls

SWARM TERMINAL enforces strict risk controls:

- **Max daily drawdown** — default 5%
- **Max position size** — default 10% of portfolio
- **Volatility lock** — halts trading on extreme volatility
- **Spread filter** — avoids high-spread markets
- **Liquidity filter** — avoids low-liquidity entries
- **Consecutive loss protection** — reduces size after losses
- **RiskAgent veto** — can block any trade

---

## Development

```bash
# Backend only
cd apps/api
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend only
cd apps/dashboard
npm install
npm run dev

# Worker only
cd apps/api
celery -A app.celery_app worker --loglevel=info
```

---

## Disclaimer

This platform is for **educational and research purposes only**.
- No real trades are executed
- Past simulations do not predict future performance
- All signals are probabilistic estimates
- NOT financial advice
