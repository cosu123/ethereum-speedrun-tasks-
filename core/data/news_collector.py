"""RSS news collector with sentiment analysis."""
import feedparser
import httpx
from datetime import datetime
from typing import Any
import structlog

logger = structlog.get_logger()

CRYPTO_RSS_FEEDS = [
    {"url": "https://cointelegraph.com/rss", "source": "cointelegraph"},
    {"url": "https://bitcoinmagazine.com/.rss/full/", "source": "bitcoin_magazine"},
    {"url": "https://decrypt.co/feed", "source": "decrypt"},
    {"url": "https://cryptoslate.com/feed/", "source": "cryptoslate"},
    {"url": "https://cryptobriefing.com/feed/", "source": "cryptobriefing"},
]

CRYPTO_KEYWORDS = [
    "bitcoin", "ethereum", "crypto", "blockchain", "defi", "nft",
    "etf", "sec", "regulation", "hack", "exploit", "whale", "altcoin",
    "bull", "bear", "rally", "crash", "ath", "halving", "liquidation",
]


class NewsCollector:
    def __init__(self):
        pass

    def _estimate_sentiment(self, text: str) -> tuple[float, str]:
        """Simple keyword-based sentiment estimation (no external API required)."""
        text = text.lower()
        positive_words = [
            "surge", "rally", "gain", "bull", "buy", "rise", "high", "record",
            "ath", "breakout", "strong", "positive", "adoption", "approve",
            "launch", "growth", "recover", "moon", "partnership",
        ]
        negative_words = [
            "crash", "drop", "fall", "bear", "sell", "low", "hack", "exploit",
            "ban", "restrict", "warning", "risk", "loss", "decline", "collapse",
            "liquidation", "fear", "concern", "threat", "scam", "fraud",
        ]

        pos_count = sum(1 for w in positive_words if w in text)
        neg_count = sum(1 for w in negative_words if w in text)
        total = pos_count + neg_count

        if total == 0:
            return 0.0, "NEUTRAL"

        score = (pos_count - neg_count) / total
        if score > 0.2:
            label = "POSITIVE"
        elif score < -0.2:
            label = "NEGATIVE"
        else:
            label = "NEUTRAL"

        return round(score, 3), label

    def _is_crypto_relevant(self, text: str) -> tuple[bool, list[str]]:
        text_lower = text.lower()
        found = [k for k in CRYPTO_KEYWORDS if k in text_lower]
        return len(found) > 0, found

    async def fetch_rss_news(self, max_items: int = 50) -> list[dict]:
        """Fetch and parse RSS feeds."""
        all_articles = []

        for feed_info in CRYPTO_RSS_FEEDS:
            try:
                feed = feedparser.parse(feed_info["url"])
                for entry in feed.entries[:10]:
                    title = entry.get("title", "")
                    summary = entry.get("summary", "") or entry.get("description", "")
                    url = entry.get("link", "")

                    full_text = f"{title} {summary}"
                    is_relevant, keywords = self._is_crypto_relevant(full_text)

                    if not is_relevant:
                        continue

                    sentiment_score, sentiment_label = self._estimate_sentiment(full_text)
                    pub_date = entry.get("published_parsed")
                    if pub_date:
                        from time import mktime
                        time = datetime.utcfromtimestamp(mktime(pub_date))
                    else:
                        time = datetime.utcnow()

                    all_articles.append(
                        {
                            "time": time.isoformat(),
                            "title": title[:500],
                            "summary": summary[:1000] if summary else None,
                            "url": url,
                            "source": feed_info["source"],
                            "sentiment_score": sentiment_score,
                            "sentiment_label": sentiment_label,
                            "relevance_score": min(len(keywords) / 5.0, 1.0),
                            "keywords": keywords[:10],
                        }
                    )
            except Exception as e:
                logger.warning("rss_feed_error", source=feed_info["source"], error=str(e))

        all_articles.sort(key=lambda x: x["time"], reverse=True)
        return all_articles[:max_items]
