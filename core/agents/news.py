"""News Agent - macro events, regulations, ETF, hacks."""
from typing import Any
from datetime import datetime, timedelta
from core.agents.base import BaseAgent
import structlog

logger = structlog.get_logger()

BULLISH_KEYWORDS = [
    "etf approved", "etf approval", "institutional adoption", "partnership",
    "launch", "upgrade", "upgrade complete", "record", "record high",
    "rally", "surge", "recovery", "positive", "bullish", "buy",
]

BEARISH_KEYWORDS = [
    "hack", "exploit", "breach", "stolen", "scam", "fraud",
    "ban", "restrict", "regulation crackdown", "sec charges",
    "crash", "collapse", "liquidation", "bear",
    "geopolitical", "war", "sanction",
]

NEUTRAL_HIGH_IMPACT = [
    "fed", "fomc", "interest rate", "inflation", "cpi", "employment",
    "gdp", "recession",
]


class NewsAgent(BaseAgent):
    name = "NewsAgent"

    async def analyze(self, symbol: str, context: dict[str, Any]) -> dict:
        news_items = context.get("news", [])

        if not news_items:
            return self._build_output(
                "HOLD", 0.3, 0.5,
                "No recent news data available",
                "LOW",
            )

        try:
            # Only analyze recent news (last 4 hours)
            recent_cutoff = datetime.utcnow() - timedelta(hours=4)
            recent_news = []
            for item in news_items:
                try:
                    item_time = datetime.fromisoformat(item["time"].replace("Z", ""))
                    if item_time >= recent_cutoff:
                        recent_news.append(item)
                except Exception:
                    recent_news.append(item)

            if not recent_news:
                recent_news = news_items[:5]

            bullish_signals = 0
            bearish_signals = 0
            high_impact = 0
            analyzed_titles = []

            for item in recent_news[:20]:
                title_lower = (item.get("title", "") + " " + (item.get("summary", "") or "")).lower()
                sentiment = self._safe_float(item.get("sentiment_score", 0))

                is_bullish = any(k in title_lower for k in BULLISH_KEYWORDS)
                is_bearish = any(k in title_lower for k in BEARISH_KEYWORDS)
                is_macro = any(k in title_lower for k in NEUTRAL_HIGH_IMPACT)

                if is_macro:
                    high_impact += 1

                if is_bullish and not is_bearish:
                    bullish_signals += 1
                    analyzed_titles.append(f"[BULL] {item['title'][:80]}")
                elif is_bearish and not is_bullish:
                    bearish_signals += 1
                    analyzed_titles.append(f"[BEAR] {item['title'][:80]}")
                elif sentiment > 0.2:
                    bullish_signals += 0.5
                elif sentiment < -0.2:
                    bearish_signals += 0.5

            total = bullish_signals + bearish_signals
            if total == 0:
                return self._build_output(
                    "HOLD", 0.4, 0.5,
                    f"Analyzed {len(recent_news)} articles. No strong directional signals.",
                    "LOW",
                    {"articles_analyzed": len(recent_news), "high_impact_events": high_impact},
                )

            bull_ratio = bullish_signals / total

            if bull_ratio > 0.65:
                final_signal = "BUY"
                confidence = min(0.85, 0.5 + bull_ratio * 0.4)
                score = confidence
            elif bull_ratio < 0.35:
                final_signal = "SELL"
                confidence = min(0.85, 0.5 + (1 - bull_ratio) * 0.4)
                score = 1 - confidence
            else:
                final_signal = "HOLD"
                confidence = 0.5
                score = 0.5

            # High-impact macro events increase risk
            risk_level = "HIGH" if high_impact >= 2 else "MEDIUM" if bearish_signals > 2 else "LOW"

            reasoning = (
                f"Analyzed {len(recent_news)} recent articles. "
                f"Bullish signals: {int(bullish_signals)}, Bearish signals: {int(bearish_signals)}. "
                f"High-impact macro events: {high_impact}. "
                f"Top articles: {'; '.join(analyzed_titles[:3]) if analyzed_titles else 'None flagged'}."
            )

            return self._build_output(
                final_signal, confidence, score, reasoning, risk_level,
                {
                    "articles_analyzed": len(recent_news),
                    "bullish_signals": int(bullish_signals),
                    "bearish_signals": int(bearish_signals),
                    "high_impact_events": high_impact,
                    "bull_ratio": round(bull_ratio, 3),
                },
            )

        except Exception as e:
            logger.error("news_agent_error", symbol=symbol, error=str(e))
            return self._build_output("HOLD", 0.3, 0.5, f"News analysis error: {e}", "MEDIUM")
