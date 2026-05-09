"""Reddit sentiment collector via asyncpraw."""
from datetime import datetime
from typing import Any
import structlog

logger = structlog.get_logger()

CRYPTO_SUBREDDITS = [
    "CryptoCurrency",
    "ethereum",
    "Bitcoin",
    "CryptoMarkets",
    "ethfinance",
    "solana",
]

ASSET_KEYWORDS = {
    "ETHUSDT": ["ethereum", "eth", "$eth"],
    "BTCUSDT": ["bitcoin", "btc", "$btc"],
    "SOLUSDT": ["solana", "sol", "$sol"],
}


class RedditCollector:
    def __init__(self, client_id: str, client_secret: str, user_agent: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.user_agent = user_agent
        self._reddit = None

    async def _get_reddit(self):
        if self._reddit is None and self.client_id:
            try:
                import asyncpraw
                self._reddit = asyncpraw.Reddit(
                    client_id=self.client_id,
                    client_secret=self.client_secret,
                    user_agent=self.user_agent,
                )
            except Exception as e:
                logger.warning("reddit_init_error", error=str(e))
        return self._reddit

    def _score_post(self, text: str) -> tuple[float, str, list[str]]:
        """Score post sentiment using keyword matching."""
        text_lower = text.lower()
        bullish = ["buy", "long", "bull", "moon", "ath", "breakout", "accumulate",
                   "bullish", "uptrend", "rally", "gains", "pump", "launch"]
        bearish = ["sell", "short", "bear", "crash", "dump", "correction", "resistance",
                   "bearish", "downtrend", "fall", "dip", "scam", "warning"]

        bull_count = sum(1 for w in bullish if w in text_lower)
        bear_count = sum(1 for w in bearish if w in text_lower)
        total = bull_count + bear_count

        found_keywords = [w for w in bullish + bearish if w in text_lower][:10]

        if total == 0:
            return 0.0, "NEUTRAL", found_keywords
        score = (bull_count - bear_count) / total
        label = "POSITIVE" if score > 0.1 else "NEGATIVE" if score < -0.1 else "NEUTRAL"
        return round(score, 3), label, found_keywords

    async def fetch_sentiment(self, symbol: str = "ETHUSDT", limit: int = 100) -> dict:
        """Fetch and analyze Reddit sentiment for a symbol."""
        keywords = ASSET_KEYWORDS.get(symbol, [])
        if not keywords:
            return self._empty_sentiment(symbol)

        reddit = await self._get_reddit()
        if not reddit:
            return self._empty_sentiment(symbol)

        scores = []
        try:
            for subreddit_name in CRYPTO_SUBREDDITS[:3]:
                subreddit = await reddit.subreddit(subreddit_name)
                async for post in subreddit.hot(limit=limit // len(CRYPTO_SUBREDDITS[:3])):
                    text = f"{post.title} {post.selftext}"
                    if any(kw in text.lower() for kw in keywords):
                        score, label, _ = self._score_post(text)
                        scores.append(score)
        except Exception as e:
            logger.warning("reddit_fetch_error", error=str(e))

        if not scores:
            return self._empty_sentiment(symbol)

        avg_score = sum(scores) / len(scores)
        bullish = sum(1 for s in scores if s > 0.1) / len(scores) * 100
        bearish = sum(1 for s in scores if s < -0.1) / len(scores) * 100
        neutral = 100 - bullish - bearish

        return {
            "symbol": symbol,
            "source": "reddit",
            "sentiment_score": round(avg_score, 3),
            "sentiment_label": "POSITIVE" if avg_score > 0.1 else "NEGATIVE" if avg_score < -0.1 else "NEUTRAL",
            "volume": len(scores),
            "bullish_pct": round(bullish, 2),
            "bearish_pct": round(bearish, 2),
            "neutral_pct": round(neutral, 2),
            "time": datetime.utcnow().isoformat(),
        }

    def _empty_sentiment(self, symbol: str) -> dict:
        return {
            "symbol": symbol,
            "source": "reddit",
            "sentiment_score": 0.0,
            "sentiment_label": "NEUTRAL",
            "volume": 0,
            "bullish_pct": 33.33,
            "bearish_pct": 33.33,
            "neutral_pct": 33.34,
            "time": datetime.utcnow().isoformat(),
        }
