"""Polymarket prediction market data collector."""
import httpx
from datetime import datetime
import structlog

logger = structlog.get_logger()

POLYMARKET_CLOB = "https://clob.polymarket.com"
POLYMARKET_GAMMA = "https://gamma-api.polymarket.com"


class PolymarketCollector:
    def __init__(self, api_key: str = ""):
        self.api_key = api_key

    async def fetch_markets(self, limit: int = 20, category: str | None = None) -> list[dict]:
        """Fetch active prediction markets."""
        params: dict = {"limit": limit, "active": "true", "closed": "false"}
        if category:
            params["category"] = category

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{POLYMARKET_GAMMA}/markets",
                    params=params,
                )
                response.raise_for_status()
                data = response.json()

                markets = []
                items = data if isinstance(data, list) else data.get("data", data.get("markets", []))

                for item in items:
                    markets.append(
                        {
                            "external_id": item.get("id") or item.get("conditionId"),
                            "title": item.get("question") or item.get("title", ""),
                            "category": item.get("category", "crypto"),
                            "end_date": item.get("endDate") or item.get("end_date"),
                            "yes_price": float(item.get("outcomePrices", [0.5])[0]) if item.get("outcomePrices") else None,
                            "no_price": float(item.get("outcomePrices", [0.5, 0.5])[1]) if item.get("outcomePrices") else None,
                            "volume_24h": float(item.get("volume24hr", 0) or 0),
                            "total_volume": float(item.get("volume", 0) or 0),
                            "liquidity": float(item.get("liquidity", 0) or 0),
                            "is_resolved": bool(item.get("closed") or item.get("resolved")),
                        }
                    )
                return markets
        except Exception as e:
            logger.error("polymarket_fetch_error", error=str(e))
            return []

    async def fetch_crypto_markets(self) -> list[dict]:
        """Fetch crypto-related prediction markets."""
        return await self.fetch_markets(limit=30, category="crypto")
