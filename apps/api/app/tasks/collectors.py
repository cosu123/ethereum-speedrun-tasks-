"""Celery tasks for data collection."""
import asyncio
from app.celery_app import celery_app
import structlog

logger = structlog.get_logger()

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
INTERVALS = ["1m", "5m", "15m", "1h", "4h", "1d"]


def run_async(coro):
    """Run async coroutine in Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="app.tasks.collectors.collect_binance_candles", bind=True, max_retries=3)
def collect_binance_candles(self):
    """Collect OHLCV candles from Binance."""
    async def _collect():
        from core.data.binance_collector import BinanceCollector
        from app.database import AsyncSessionLocal
        from app.models.asset import Asset
        from app.config import settings
        from sqlalchemy import select, text

        collector = BinanceCollector(
            api_key=settings.binance_api_key,
            secret=settings.binance_secret,
        )

        async with AsyncSessionLocal() as db:
            for symbol in SYMBOLS:
                asset_result = await db.execute(
                    select(Asset).where(Asset.symbol == symbol)
                )
                asset = asset_result.scalar_one_or_none()
                if not asset:
                    continue

                for interval in ["1h", "4h", "1d"]:
                    candles = await collector.fetch_klines(symbol, interval, limit=100)
                    if not candles:
                        continue

                    for c in candles:
                        await db.execute(
                            text("""
                                INSERT INTO candles (time, asset_id, interval, open, high, low, close, volume, quote_volume, trades_count, source)
                                VALUES (:time, :asset_id, :interval, :open, :high, :low, :close, :volume, :quote_volume, :trades_count, :source)
                                ON CONFLICT (asset_id, interval, time) DO UPDATE
                                SET close = EXCLUDED.close, volume = EXCLUDED.volume
                            """),
                            {
                                "time": c["time"],
                                "asset_id": str(asset.id),
                                "interval": interval,
                                "open": c["open"],
                                "high": c["high"],
                                "low": c["low"],
                                "close": c["close"],
                                "volume": c["volume"],
                                "quote_volume": c.get("quote_volume"),
                                "trades_count": c.get("trades_count"),
                                "source": "binance",
                            },
                        )
                    await db.commit()
                    logger.info("candles_collected", symbol=symbol, interval=interval, count=len(candles))

        await collector.close()

    try:
        run_async(_collect())
    except Exception as exc:
        logger.error("collect_candles_failed", error=str(exc))
        raise self.retry(exc=exc, countdown=30)


@celery_app.task(name="app.tasks.collectors.collect_coingecko_prices", bind=True, max_retries=3)
def collect_coingecko_prices(self):
    """Collect current prices from CoinGecko."""
    async def _collect():
        from core.data.coingecko_collector import CoinGeckoCollector
        from app.database import AsyncSessionLocal
        from app.config import settings
        from sqlalchemy import text

        collector = CoinGeckoCollector(api_key=settings.coingecko_api_key)
        prices = await collector.fetch_prices(SYMBOLS)

        if not prices:
            return

        async with AsyncSessionLocal() as db:
            for p in prices:
                from app.models.asset import Asset
                from sqlalchemy import select
                asset_result = await db.execute(select(Asset).where(Asset.symbol == p["symbol"]))
                asset = asset_result.scalar_one_or_none()
                if not asset:
                    continue

                await db.execute(
                    text("""
                        INSERT INTO prices (time, asset_id, price, volume_24h, market_cap, price_change_24h, source)
                        VALUES (NOW(), :asset_id, :price, :volume_24h, :market_cap, :price_change_24h, 'coingecko')
                    """),
                    {
                        "asset_id": str(asset.id),
                        "price": p["price"],
                        "volume_24h": p.get("volume_24h"),
                        "market_cap": p.get("market_cap"),
                        "price_change_24h": p.get("price_change_24h"),
                    },
                )
            await db.commit()

        await collector.close()
        logger.info("coingecko_prices_collected", count=len(prices))

    try:
        run_async(_collect())
    except Exception as exc:
        logger.error("collect_prices_failed", error=str(exc))
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="app.tasks.collectors.collect_news", bind=True, max_retries=3)
def collect_news(self):
    """Collect news from RSS feeds."""
    async def _collect():
        from core.data.news_collector import NewsCollector
        from app.database import AsyncSessionLocal
        from sqlalchemy import text

        collector = NewsCollector()
        articles = await collector.fetch_rss_news(max_items=30)

        if not articles:
            return

        async with AsyncSessionLocal() as db:
            for article in articles:
                await db.execute(
                    text("""
                        INSERT INTO news_events (time, title, summary, url, source, sentiment_score, sentiment_label, relevance_score, keywords)
                        VALUES (:time, :title, :summary, :url, :source, :sentiment_score, :sentiment_label, :relevance_score, :keywords)
                        ON CONFLICT DO NOTHING
                    """),
                    {
                        "time": article["time"],
                        "title": article["title"],
                        "summary": article.get("summary"),
                        "url": article.get("url"),
                        "source": article.get("source"),
                        "sentiment_score": article.get("sentiment_score"),
                        "sentiment_label": article.get("sentiment_label"),
                        "relevance_score": article.get("relevance_score"),
                        "keywords": article.get("keywords", []),
                    },
                )
            await db.commit()

        logger.info("news_collected", count=len(articles))

        # Broadcast to WebSocket clients
        from app.websockets.manager import manager
        await manager.broadcast(
            {"type": "news_update", "data": articles[:5]},
            topic="news",
        )

    try:
        run_async(_collect())
    except Exception as exc:
        logger.error("collect_news_failed", error=str(exc))
        raise self.retry(exc=exc, countdown=120)


@celery_app.task(name="app.tasks.collectors.collect_sentiment", bind=True, max_retries=3)
def collect_sentiment(self):
    """Collect Reddit sentiment."""
    async def _collect():
        from core.data.reddit_collector import RedditCollector
        from app.database import AsyncSessionLocal
        from app.models.asset import Asset
        from app.config import settings
        from sqlalchemy import select, text

        collector = RedditCollector(
            client_id=settings.reddit_client_id,
            client_secret=settings.reddit_client_secret,
            user_agent=settings.reddit_user_agent,
        )

        async with AsyncSessionLocal() as db:
            for symbol in SYMBOLS:
                sentiment = await collector.fetch_sentiment(symbol)

                asset_result = await db.execute(select(Asset).where(Asset.symbol == symbol))
                asset = asset_result.scalar_one_or_none()
                if not asset:
                    continue

                await db.execute(
                    text("""
                        INSERT INTO sentiment_snapshots (time, asset_id, source, sentiment_score, sentiment_label,
                            volume, bullish_pct, bearish_pct, neutral_pct)
                        VALUES (NOW(), :asset_id, :source, :sentiment_score, :sentiment_label,
                            :volume, :bullish_pct, :bearish_pct, :neutral_pct)
                    """),
                    {
                        "asset_id": str(asset.id),
                        "source": "reddit",
                        "sentiment_score": sentiment["sentiment_score"],
                        "sentiment_label": sentiment["sentiment_label"],
                        "volume": sentiment.get("volume"),
                        "bullish_pct": sentiment.get("bullish_pct"),
                        "bearish_pct": sentiment.get("bearish_pct"),
                        "neutral_pct": sentiment.get("neutral_pct"),
                    },
                )
            await db.commit()

        logger.info("sentiment_collected", symbols=SYMBOLS)

    try:
        run_async(_collect())
    except Exception as exc:
        logger.error("collect_sentiment_failed", error=str(exc))
        raise self.retry(exc=exc, countdown=180)
