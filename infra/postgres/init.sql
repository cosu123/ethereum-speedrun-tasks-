-- SWARM TERMINAL - PostgreSQL + TimescaleDB Schema
-- ============================================================

CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ============================================================
-- ASSETS
-- ============================================================
CREATE TABLE IF NOT EXISTS assets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100),
    asset_type VARCHAR(20) NOT NULL DEFAULT 'crypto', -- crypto, forex, index
    base_currency VARCHAR(10),
    quote_currency VARCHAR(10),
    exchange VARCHAR(50),
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- PRICES (TimescaleDB hypertable)
-- ============================================================
CREATE TABLE IF NOT EXISTS prices (
    time TIMESTAMPTZ NOT NULL,
    asset_id UUID NOT NULL REFERENCES assets(id),
    price NUMERIC(24, 8) NOT NULL,
    volume_24h NUMERIC(24, 2),
    market_cap NUMERIC(24, 2),
    price_change_24h NUMERIC(10, 4),
    source VARCHAR(50) NOT NULL DEFAULT 'coingecko'
);

SELECT create_hypertable('prices', 'time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_prices_asset_time ON prices (asset_id, time DESC);

-- ============================================================
-- CANDLES (TimescaleDB hypertable)
-- ============================================================
CREATE TABLE IF NOT EXISTS candles (
    time TIMESTAMPTZ NOT NULL,
    asset_id UUID NOT NULL REFERENCES assets(id),
    interval VARCHAR(10) NOT NULL, -- 1m, 5m, 15m, 1h, 4h, 1d
    open NUMERIC(24, 8) NOT NULL,
    high NUMERIC(24, 8) NOT NULL,
    low NUMERIC(24, 8) NOT NULL,
    close NUMERIC(24, 8) NOT NULL,
    volume NUMERIC(24, 8) NOT NULL,
    quote_volume NUMERIC(24, 8),
    trades_count INTEGER,
    source VARCHAR(50) NOT NULL DEFAULT 'binance'
);

SELECT create_hypertable('candles', 'time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_candles_asset_interval_time ON candles (asset_id, interval, time DESC);
CREATE UNIQUE INDEX IF NOT EXISTS idx_candles_unique ON candles (asset_id, interval, time);

-- ============================================================
-- ORDERBOOKS (TimescaleDB hypertable)
-- ============================================================
CREATE TABLE IF NOT EXISTS orderbooks (
    time TIMESTAMPTZ NOT NULL,
    asset_id UUID NOT NULL REFERENCES assets(id),
    bids JSONB NOT NULL DEFAULT '[]', -- [[price, size], ...]
    asks JSONB NOT NULL DEFAULT '[]',
    best_bid NUMERIC(24, 8),
    best_ask NUMERIC(24, 8),
    spread NUMERIC(24, 8),
    imbalance NUMERIC(6, 4), -- -1.0 to 1.0
    source VARCHAR(50) NOT NULL DEFAULT 'binance'
);

SELECT create_hypertable('orderbooks', 'time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_orderbooks_asset_time ON orderbooks (asset_id, time DESC);

-- ============================================================
-- TRADES (TimescaleDB hypertable)
-- ============================================================
CREATE TABLE IF NOT EXISTS trades (
    time TIMESTAMPTZ NOT NULL,
    asset_id UUID NOT NULL REFERENCES assets(id),
    trade_id VARCHAR(64),
    price NUMERIC(24, 8) NOT NULL,
    quantity NUMERIC(24, 8) NOT NULL,
    side VARCHAR(4) NOT NULL, -- BUY | SELL
    is_maker BOOLEAN,
    source VARCHAR(50) NOT NULL DEFAULT 'binance'
);

SELECT create_hypertable('trades', 'time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_trades_asset_time ON trades (asset_id, time DESC);

-- ============================================================
-- AGENT REASONING (TimescaleDB hypertable)
-- ============================================================
CREATE TABLE IF NOT EXISTS agent_reasoning (
    time TIMESTAMPTZ NOT NULL,
    id UUID DEFAULT uuid_generate_v4(),
    agent VARCHAR(50) NOT NULL,
    asset_id UUID REFERENCES assets(id),
    signal VARCHAR(10) NOT NULL, -- BUY | SELL | HOLD | WAIT
    confidence NUMERIC(5, 4) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    score NUMERIC(5, 4) NOT NULL,
    reasoning TEXT NOT NULL,
    risk_level VARCHAR(10) NOT NULL, -- LOW | MEDIUM | HIGH | CRITICAL
    supporting_data JSONB DEFAULT '{}',
    model_used VARCHAR(50),
    tokens_used INTEGER
);

SELECT create_hypertable('agent_reasoning', 'time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_agent_reasoning_agent_time ON agent_reasoning (agent, time DESC);
CREATE INDEX IF NOT EXISTS idx_agent_reasoning_asset_time ON agent_reasoning (asset_id, time DESC);

-- ============================================================
-- SIGNALS
-- ============================================================
CREATE TABLE IF NOT EXISTS signals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    asset_id UUID NOT NULL REFERENCES assets(id),
    signal VARCHAR(10) NOT NULL,
    confidence NUMERIC(5, 4) NOT NULL,
    final_score NUMERIC(5, 4) NOT NULL,
    agent_scores JSONB NOT NULL DEFAULT '{}', -- per-agent weighted scores
    explanation TEXT NOT NULL,
    recommended_size_pct NUMERIC(5, 4),
    stop_loss_pct NUMERIC(6, 4),
    take_profit_pct NUMERIC(6, 4),
    risk_level VARCHAR(10) NOT NULL,
    is_executed BOOLEAN DEFAULT FALSE,
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_signals_asset_time ON signals (asset_id, time DESC);
CREATE INDEX IF NOT EXISTS idx_signals_signal ON signals (signal);

-- ============================================================
-- SIMULATIONS
-- ============================================================
CREATE TABLE IF NOT EXISTS simulations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    asset_id UUID NOT NULL REFERENCES assets(id),
    simulation_type VARCHAR(30) NOT NULL, -- monte_carlo | scenario | probability_tree
    scenarios JSONB NOT NULL DEFAULT '[]',
    summary JSONB NOT NULL DEFAULT '{}',
    horizon_hours INTEGER NOT NULL DEFAULT 24,
    iterations INTEGER NOT NULL DEFAULT 1000,
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_simulations_asset_time ON simulations (asset_id, time DESC);

-- ============================================================
-- PAPER ORDERS
-- ============================================================
CREATE TABLE IF NOT EXISTS paper_orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    asset_id UUID NOT NULL REFERENCES assets(id),
    signal_id UUID REFERENCES signals(id),
    order_type VARCHAR(10) NOT NULL, -- MARKET | LIMIT
    side VARCHAR(4) NOT NULL,        -- BUY | SELL
    status VARCHAR(10) NOT NULL DEFAULT 'PENDING', -- PENDING | OPEN | FILLED | CANCELLED | REJECTED
    quantity NUMERIC(24, 8) NOT NULL,
    limit_price NUMERIC(24, 8),
    fill_price NUMERIC(24, 8),
    fill_time TIMESTAMPTZ,
    commission NUMERIC(24, 8) DEFAULT 0,
    stop_loss NUMERIC(24, 8),
    take_profit NUMERIC(24, 8),
    simulated_latency_ms INTEGER,
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_paper_orders_asset ON paper_orders (asset_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_paper_orders_status ON paper_orders (status);

-- ============================================================
-- POSITIONS
-- ============================================================
CREATE TABLE IF NOT EXISTS positions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at TIMESTAMPTZ,
    asset_id UUID NOT NULL REFERENCES assets(id),
    side VARCHAR(4) NOT NULL,
    quantity NUMERIC(24, 8) NOT NULL,
    entry_price NUMERIC(24, 8) NOT NULL,
    exit_price NUMERIC(24, 8),
    current_price NUMERIC(24, 8),
    unrealized_pnl NUMERIC(18, 4),
    realized_pnl NUMERIC(18, 4),
    status VARCHAR(10) NOT NULL DEFAULT 'OPEN', -- OPEN | CLOSED
    open_order_id UUID REFERENCES paper_orders(id),
    close_order_id UUID REFERENCES paper_orders(id),
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_positions_asset_status ON positions (asset_id, status);

-- ============================================================
-- PNL HISTORY (TimescaleDB hypertable)
-- ============================================================
CREATE TABLE IF NOT EXISTS pnl_history (
    time TIMESTAMPTZ NOT NULL,
    portfolio_value NUMERIC(18, 4) NOT NULL,
    cash_balance NUMERIC(18, 4) NOT NULL,
    positions_value NUMERIC(18, 4) NOT NULL,
    daily_pnl NUMERIC(18, 4),
    total_pnl NUMERIC(18, 4),
    total_pnl_pct NUMERIC(8, 4),
    drawdown_pct NUMERIC(8, 4),
    win_rate NUMERIC(5, 4),
    sharpe_ratio NUMERIC(8, 4),
    profit_factor NUMERIC(8, 4),
    total_trades INTEGER DEFAULT 0
);

SELECT create_hypertable('pnl_history', 'time', if_not_exists => TRUE);

-- ============================================================
-- RISK EVENTS (TimescaleDB hypertable)
-- ============================================================
CREATE TABLE IF NOT EXISTS risk_events (
    time TIMESTAMPTZ NOT NULL,
    id UUID DEFAULT uuid_generate_v4(),
    event_type VARCHAR(30) NOT NULL, -- DRAWDOWN_LIMIT | VOLATILITY_LOCK | SPREAD_FILTER | etc
    severity VARCHAR(10) NOT NULL,   -- INFO | WARNING | CRITICAL
    asset_id UUID REFERENCES assets(id),
    description TEXT NOT NULL,
    action_taken VARCHAR(50),
    metadata JSONB DEFAULT '{}'
);

SELECT create_hypertable('risk_events', 'time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_risk_events_type_time ON risk_events (event_type, time DESC);

-- ============================================================
-- NEWS EVENTS (TimescaleDB hypertable)
-- ============================================================
CREATE TABLE IF NOT EXISTS news_events (
    time TIMESTAMPTZ NOT NULL,
    id UUID DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL,
    summary TEXT,
    url TEXT,
    source VARCHAR(100),
    sentiment_score NUMERIC(4, 3), -- -1.0 to 1.0
    sentiment_label VARCHAR(10),   -- POSITIVE | NEGATIVE | NEUTRAL
    relevance_score NUMERIC(4, 3),
    keywords TEXT[],
    asset_ids UUID[],
    raw_content TEXT
);

SELECT create_hypertable('news_events', 'time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_news_events_time ON news_events (time DESC);
CREATE INDEX IF NOT EXISTS idx_news_events_sentiment ON news_events (sentiment_label, time DESC);

-- ============================================================
-- SENTIMENT SNAPSHOTS (TimescaleDB hypertable)
-- ============================================================
CREATE TABLE IF NOT EXISTS sentiment_snapshots (
    time TIMESTAMPTZ NOT NULL,
    asset_id UUID REFERENCES assets(id),
    source VARCHAR(30) NOT NULL, -- reddit | twitter | combined
    sentiment_score NUMERIC(4, 3) NOT NULL,
    sentiment_label VARCHAR(10) NOT NULL,
    volume INTEGER,  -- number of posts/mentions analyzed
    bullish_pct NUMERIC(5, 2),
    bearish_pct NUMERIC(5, 2),
    neutral_pct NUMERIC(5, 2),
    top_keywords TEXT[],
    fear_greed_index NUMERIC(5, 2), -- 0-100
    metadata JSONB DEFAULT '{}'
);

SELECT create_hypertable('sentiment_snapshots', 'time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS idx_sentiment_asset_source_time ON sentiment_snapshots (asset_id, source, time DESC);

-- ============================================================
-- POLYMARKET EVENTS
-- ============================================================
CREATE TABLE IF NOT EXISTS polymarket_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    external_id VARCHAR(100) UNIQUE,
    title TEXT NOT NULL,
    category VARCHAR(50),
    end_date TIMESTAMPTZ,
    yes_price NUMERIC(6, 4),
    no_price NUMERIC(6, 4),
    volume_24h NUMERIC(24, 2),
    total_volume NUMERIC(24, 2),
    liquidity NUMERIC(24, 2),
    is_resolved BOOLEAN DEFAULT FALSE,
    resolution VARCHAR(10),
    related_assets UUID[],
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_polymarket_events_category ON polymarket_events (category);

-- ============================================================
-- SEED DATA
-- ============================================================
INSERT INTO assets (symbol, name, asset_type, base_currency, quote_currency, exchange) VALUES
    ('BTCUSDT', 'Bitcoin', 'crypto', 'BTC', 'USDT', 'binance'),
    ('ETHUSDT', 'Ethereum', 'crypto', 'ETH', 'USDT', 'binance'),
    ('SOLUSDT', 'Solana', 'crypto', 'SOL', 'USDT', 'binance'),
    ('BNBUSDT', 'BNB', 'crypto', 'BNB', 'USDT', 'binance'),
    ('ADAUSDT', 'Cardano', 'crypto', 'ADA', 'USDT', 'binance')
ON CONFLICT (symbol) DO NOTHING;
