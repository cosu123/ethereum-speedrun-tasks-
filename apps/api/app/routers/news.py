from fastapi import APIRouter
from sqlalchemy import text

router = APIRouter(prefix="/news", tags=["news"])


@router.get("/feed")
async def get_news_feed(limit: int = 50):
    """Get latest news events."""
    from app.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            text("""
                SELECT id, time, title, summary, url, source,
                       sentiment_score, sentiment_label, keywords
                FROM news_events
                ORDER BY time DESC
                LIMIT :limit
            """),
            {"limit": limit},
        )
        rows = result.fetchall()

    return [
        {
            "id": str(r.id),
            "time": r.time.isoformat(),
            "title": r.title,
            "summary": r.summary,
            "url": r.url,
            "source": r.source,
            "sentiment_score": float(r.sentiment_score) if r.sentiment_score else None,
            "sentiment_label": r.sentiment_label,
            "keywords": r.keywords or [],
        }
        for r in rows
    ]


@router.get("/sentiment/{symbol}")
async def get_sentiment(symbol: str, limit: int = 24):
    """Get recent sentiment snapshots for a symbol."""
    from app.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            text("""
                SELECT ss.time, ss.source, ss.sentiment_score, ss.sentiment_label,
                       ss.volume, ss.bullish_pct, ss.bearish_pct, ss.neutral_pct,
                       ss.fear_greed_index
                FROM sentiment_snapshots ss
                JOIN assets a ON ss.asset_id = a.id
                WHERE a.symbol = :symbol
                ORDER BY ss.time DESC
                LIMIT :limit
            """),
            {"symbol": symbol.upper(), "limit": limit},
        )
        rows = result.fetchall()

    return [
        {
            "time": r.time.isoformat(),
            "source": r.source,
            "sentiment_score": float(r.sentiment_score),
            "sentiment_label": r.sentiment_label,
            "volume": r.volume,
            "bullish_pct": float(r.bullish_pct) if r.bullish_pct else None,
            "bearish_pct": float(r.bearish_pct) if r.bearish_pct else None,
            "neutral_pct": float(r.neutral_pct) if r.neutral_pct else None,
            "fear_greed_index": float(r.fear_greed_index) if r.fear_greed_index else None,
        }
        for r in rows
    ]
