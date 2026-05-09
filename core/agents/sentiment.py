"""Sentiment Agent - Reddit, social, fear/greed."""
from typing import Any
from core.agents.base import BaseAgent
import structlog

logger = structlog.get_logger()


class SentimentAgent(BaseAgent):
    name = "SentimentAgent"

    async def analyze(self, symbol: str, context: dict[str, Any]) -> dict:
        sentiment_data = context.get("sentiment", {})
        fear_greed = context.get("fear_greed", {})

        if not sentiment_data and not fear_greed:
            return self._build_output(
                "HOLD", 0.3, 0.5,
                "No sentiment data available — defaulting to neutral",
                "LOW",
            )

        try:
            score = self._safe_float(sentiment_data.get("sentiment_score", 0))
            bullish_pct = self._safe_float(sentiment_data.get("bullish_pct", 33))
            bearish_pct = self._safe_float(sentiment_data.get("bearish_pct", 33))
            volume = int(sentiment_data.get("volume", 0) or 0)

            fg_value = self._safe_float(fear_greed.get("value", 50))
            fg_label = fear_greed.get("label", "Neutral")

            signals = []

            # Direct sentiment score
            if score > 0.3:
                signals.append(("BUY", 0.75))
            elif score > 0.1:
                signals.append(("BUY", 0.6))
            elif score < -0.3:
                signals.append(("SELL", 0.75))
            elif score < -0.1:
                signals.append(("SELL", 0.6))
            else:
                signals.append(("HOLD", 0.5))

            # Fear & Greed
            if fg_value < 20:
                signals.append(("BUY", 0.7))   # extreme fear = contrarian buy
            elif fg_value < 35:
                signals.append(("BUY", 0.55))
            elif fg_value > 80:
                signals.append(("SELL", 0.7))   # extreme greed = contrarian sell
            elif fg_value > 65:
                signals.append(("SELL", 0.55))
            else:
                signals.append(("HOLD", 0.5))

            # Volume confidence boost
            confidence_boost = 0.1 if volume > 50 else 0.0

            buy_signals = [s for s in signals if s[0] == "BUY"]
            sell_signals = [s for s in signals if s[0] == "SELL"]

            if len(buy_signals) > len(sell_signals):
                final_signal = "BUY"
                base_conf = sum(s[1] for s in buy_signals) / len(buy_signals)
                confidence = min(0.95, base_conf + confidence_boost)
                final_score = confidence
            elif len(sell_signals) > len(buy_signals):
                final_signal = "SELL"
                base_conf = sum(s[1] for s in sell_signals) / len(sell_signals)
                confidence = min(0.95, base_conf + confidence_boost)
                final_score = 1 - confidence
            else:
                final_signal = "HOLD"
                confidence = 0.5
                final_score = 0.5

            reasoning = (
                f"Reddit sentiment score={score:.2f} "
                f"(bullish={bullish_pct:.0f}%, bearish={bearish_pct:.0f}%), "
                f"based on {volume} posts. "
                f"Fear & Greed Index: {fg_value:.0f} ({fg_label}). "
                f"Contrarian signals {'applied' if fg_value < 20 or fg_value > 80 else 'not triggered'}."
            )

            risk_level = "HIGH" if fg_value > 80 or fg_value < 15 else "MEDIUM" if fg_value > 70 or fg_value < 30 else "LOW"

            return self._build_output(
                final_signal, confidence, final_score, reasoning, risk_level,
                {
                    "sentiment_score": round(score, 3),
                    "bullish_pct": round(bullish_pct, 2),
                    "bearish_pct": round(bearish_pct, 2),
                    "sample_volume": volume,
                    "fear_greed_value": fg_value,
                    "fear_greed_label": fg_label,
                },
            )

        except Exception as e:
            logger.error("sentiment_agent_error", symbol=symbol, error=str(e))
            return self._build_output("HOLD", 0.3, 0.5, f"Sentiment analysis error: {e}", "MEDIUM")
