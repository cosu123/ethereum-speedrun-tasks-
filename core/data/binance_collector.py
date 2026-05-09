"""Binance data collector - REST + WebSocket."""
import asyncio
import httpx
from datetime import datetime
from typing import AsyncIterator
import structlog

logger = structlog.get_logger()

BINANCE_BASE = "https://api.binance.com"
BINANCE_WS = "wss://stream.binance.com:9443/stream"


class BinanceCollector:
    def __init__(self, api_key: str = "", secret: str = ""):
        self.api_key = api_key
        self.secret = secret
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=BINANCE_BASE,
                headers={"X-MBX-APIKEY": self.api_key} if self.api_key else {},
                timeout=30.0,
            )
        return self._client

    async def fetch_klines(
        self, symbol: str, interval: str = "1h", limit: int = 200
    ) -> list[dict]:
        """Fetch OHLCV candles from Binance REST API."""
        client = await self._get_client()
        try:
            response = await client.get(
                "/api/v3/klines",
                params={"symbol": symbol, "interval": interval, "limit": limit},
            )
            response.raise_for_status()
            raw = response.json()

            return [
                {
                    "time": datetime.utcfromtimestamp(k[0] / 1000).isoformat(),
                    "open": float(k[1]),
                    "high": float(k[2]),
                    "low": float(k[3]),
                    "close": float(k[4]),
                    "volume": float(k[5]),
                    "quote_volume": float(k[7]),
                    "trades_count": int(k[8]),
                    "symbol": symbol,
                    "interval": interval,
                }
                for k in raw
            ]
        except Exception as e:
            logger.error("binance_klines_error", symbol=symbol, error=str(e))
            return []

    async def fetch_orderbook(self, symbol: str, depth: int = 20) -> dict:
        """Fetch current orderbook snapshot."""
        client = await self._get_client()
        try:
            response = await client.get(
                "/api/v3/depth",
                params={"symbol": symbol, "limit": depth},
            )
            response.raise_for_status()
            data = response.json()

            bids = [[float(p), float(q)] for p, q in data["bids"]]
            asks = [[float(p), float(q)] for p, q in data["asks"]]

            best_bid = bids[0][0] if bids else None
            best_ask = asks[0][0] if asks else None
            spread = (best_ask - best_bid) if best_bid and best_ask else None

            bid_volume = sum(q for _, q in bids)
            ask_volume = sum(q for _, q in asks)
            total_volume = bid_volume + ask_volume
            imbalance = (bid_volume - ask_volume) / total_volume if total_volume else 0

            return {
                "symbol": symbol,
                "time": datetime.utcnow().isoformat(),
                "bids": bids[:10],
                "asks": asks[:10],
                "best_bid": best_bid,
                "best_ask": best_ask,
                "spread": spread,
                "imbalance": imbalance,
            }
        except Exception as e:
            logger.error("binance_orderbook_error", symbol=symbol, error=str(e))
            return {}

    async def fetch_ticker_24h(self, symbol: str) -> dict:
        """Fetch 24h ticker statistics."""
        client = await self._get_client()
        try:
            response = await client.get(
                "/api/v3/ticker/24hr",
                params={"symbol": symbol},
            )
            response.raise_for_status()
            data = response.json()
            return {
                "symbol": symbol,
                "price": float(data["lastPrice"]),
                "open": float(data["openPrice"]),
                "high": float(data["highPrice"]),
                "low": float(data["lowPrice"]),
                "volume": float(data["volume"]),
                "quote_volume": float(data["quoteVolume"]),
                "change_pct": float(data["priceChangePercent"]),
                "trades": int(data["count"]),
                "time": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error("binance_ticker_error", symbol=symbol, error=str(e))
            return {}

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
