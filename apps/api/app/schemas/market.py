from pydantic import BaseModel
from datetime import datetime
import uuid


class CandleSchema(BaseModel):
    time: datetime
    asset_id: uuid.UUID
    interval: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: float | None = None
    trades_count: int | None = None
    source: str = "binance"

    class Config:
        from_attributes = True


class PriceSchema(BaseModel):
    time: datetime
    asset_id: uuid.UUID
    price: float
    volume_24h: float | None = None
    market_cap: float | None = None
    price_change_24h: float | None = None
    source: str = "coingecko"


class OrderbookSchema(BaseModel):
    time: datetime
    asset_id: uuid.UUID
    bids: list[list[float]]
    asks: list[list[float]]
    best_bid: float | None = None
    best_ask: float | None = None
    spread: float | None = None
    imbalance: float | None = None
    source: str = "binance"


class NewsEventSchema(BaseModel):
    time: datetime
    title: str
    summary: str | None = None
    url: str | None = None
    source: str | None = None
    sentiment_score: float | None = None
    sentiment_label: str | None = None
    relevance_score: float | None = None
    keywords: list[str] = []


class SentimentSnapshot(BaseModel):
    time: datetime
    source: str
    sentiment_score: float
    sentiment_label: str
    volume: int | None = None
    bullish_pct: float | None = None
    bearish_pct: float | None = None
    neutral_pct: float | None = None
    fear_greed_index: float | None = None
