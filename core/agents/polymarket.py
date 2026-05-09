"""Polymarket Agent - prediction market probabilities."""
from typing import Any
from core.agents.base import BaseAgent
import structlog

logger = structlog.get_logger()

BULLISH_MARKET_PATTERNS = [
    "reach", "exceed", "above", "higher", "increase", "hit",
    "surge", "rally", "bull", "up",
]
BEARISH_MARKET_PATTERNS = [
    "below", "lower", "fall", "decrease", "drop", "crash",
    "bear", "down", "fail",
]


class PolymarketAgent(BaseAgent):
    name = "PolymarketAgent"

    async def analyze(self, symbol: str, context: dict[str, Any]) -> dict:
        markets = context.get("polymarkets", [])
        asset_name = symbol.replace("USDT", "").lower()

        if not markets:
            return self._build_output(
                "HOLD", 0.3, 0.5,
                "No Polymarket data available",
                "LOW",
            )

        try:
            relevant_markets = []
            for market in markets:
                title = (market.get("title", "") or "").lower()
                if asset_name in title or "crypto" in title or "btc" in title or "eth" in title:
                    relevant_markets.append(market)

            if not relevant_markets:
                relevant_markets = markets[:5]

            bullish_probability = 0.0
            bearish_probability = 0.0
            high_volume_markets = []
            analyzed_count = 0

            for market in relevant_markets[:10]:
                yes_price = self._safe_float(market.get("yes_price", 0.5))
                no_price = self._safe_float(market.get("no_price", 0.5))
                volume = self._safe_float(market.get("volume_24h", 0))
                title = market.get("title", "")
                title_lower = title.lower()

                is_bullish_market = any(p in title_lower for p in BULLISH_MARKET_PATTERNS)
                is_bearish_market = any(p in title_lower for p in BEARISH_MARKET_PATTERNS)

                weight = min(1.0, volume / 10000 + 0.3) if volume > 0 else 0.3

                if is_bullish_market:
                    bullish_probability += yes_price * weight
                elif is_bearish_market:
                    bearish_probability += yes_price * weight
                else:
                    bullish_probability += (yes_price - 0.5) * weight * 0.5

                if volume > 5000:
                    high_volume_markets.append(
                        {"title": title[:80], "yes_price": yes_price, "volume": volume}
                    )
                analyzed_count += 1

            total_weight = analyzed_count * 0.5
            norm_bull = bullish_probability / total_weight if total_weight > 0 else 0.5
            norm_bear = bearish_probability / total_weight if total_weight > 0 else 0.5

            net_probability = norm_bull - norm_bear

            if net_probability > 0.3:
                signal = "BUY"
                confidence = min(0.85, 0.5 + net_probability)
                score = confidence
            elif net_probability < -0.3:
                signal = "SELL"
                confidence = min(0.85, 0.5 + abs(net_probability))
                score = 1 - confidence
            elif net_probability > 0.1:
                signal = "BUY"
                confidence = 0.55
                score = 0.55
            elif net_probability < -0.1:
                signal = "SELL"
                confidence = 0.55
                score = 0.45
            else:
                signal = "HOLD"
                confidence = 0.5
                score = 0.5

            reasoning = (
                f"Analyzed {analyzed_count} Polymarket prediction markets. "
                f"Net bullish probability: {net_probability:+.2f}. "
                f"High-volume markets: {len(high_volume_markets)}. "
                f"Market consensus {'bullish' if net_probability > 0 else 'bearish' if net_probability < 0 else 'neutral'}."
            )

            return self._build_output(
                signal, confidence, score, reasoning, "LOW",
                {
                    "markets_analyzed": analyzed_count,
                    "net_probability": round(net_probability, 3),
                    "bullish_weight": round(norm_bull, 3),
                    "bearish_weight": round(norm_bear, 3),
                    "high_volume_markets": high_volume_markets[:3],
                },
            )

        except Exception as e:
            logger.error("polymarket_agent_error", symbol=symbol, error=str(e))
            return self._build_output("HOLD", 0.3, 0.5, f"Polymarket analysis error: {e}", "LOW")
