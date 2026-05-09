"""CoinGecko data collector."""
import httpx
from datetime import datetime
import structlog

logger = structlog.get_logger()

COINGECKO_BASE = "https://api.coingecko.com/api/v3"
COINGECKO_PRO_BASE = "https://pro-api.coingecko.com/api/v3"

SYMBOL_TO_ID = {
    "BTCUSDT": "bitcoin",
    "ETHUSDT": "ethereum",
    "SOLUSDT": "solana",
    "BNBUSDT": "binancecoin",
    "ADAUSDT": "cardano",
}


class CoinGeckoCollector:
    def __init__(self, api_key: str = ""):
        self.api_key = api_key
        self.base_url = COINGECKO_PRO_BASE if api_key else COINGECKO_BASE
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers = {"x-cg-pro-api-key": self.api_key} if self.api_key else {}
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=30.0,
            )
        return self._client

    async def fetch_prices(self, symbols: list[str]) -> list[dict]:
        """Fetch current prices for multiple symbols."""
        ids = [SYMBOL_TO_ID.get(s) for s in symbols if s in SYMBOL_TO_ID]
        if not ids:
            return []

        client = await self._get_client()
        try:
            response = await client.get(
                "/coins/markets",
                params={
                    "vs_currency": "usd",
                    "ids": ",".join(ids),
                    "order": "market_cap_desc",
                    "per_page": 50,
                    "page": 1,
                    "price_change_percentage": "24h",
                },
            )
            response.raise_for_status()
            data = response.json()

            results = []
            for item in data:
                symbol = next(
                    (k for k, v in SYMBOL_TO_ID.items() if v == item["id"]),
                    None,
                )
                if symbol:
                    results.append(
                        {
                            "symbol": symbol,
                            "price": item.get("current_price"),
                            "market_cap": item.get("market_cap"),
                            "volume_24h": item.get("total_volume"),
                            "price_change_24h": item.get("price_change_percentage_24h"),
                            "time": datetime.utcnow().isoformat(),
                        }
                    )
            return results
        except Exception as e:
            logger.error("coingecko_prices_error", error=str(e))
            return []

    async def fetch_fear_greed(self) -> dict:
        """Fetch Fear & Greed index from alternative.me (no key required)."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get("https://api.alternative.me/fng/")
                response.raise_for_status()
                data = response.json()
                if data.get("data"):
                    item = data["data"][0]
                    return {
                        "value": int(item["value"]),
                        "label": item["value_classification"],
                        "timestamp": item["timestamp"],
                    }
        except Exception as e:
            logger.warning("fear_greed_error", error=str(e))
        return {"value": 50, "label": "Neutral", "timestamp": None}

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
