from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from app.database import get_db
from app.models.asset import Asset
from app.models.candle import Candle
from app.schemas.market import CandleSchema
from datetime import datetime, timedelta
import uuid

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/assets")
async def list_assets(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Asset).where(Asset.is_active == True))
    assets = result.scalars().all()
    return [
        {
            "id": str(a.id),
            "symbol": a.symbol,
            "name": a.name,
            "asset_type": a.asset_type,
            "base_currency": a.base_currency,
            "quote_currency": a.quote_currency,
            "exchange": a.exchange,
        }
        for a in assets
    ]


@router.get("/candles/{symbol}")
async def get_candles(
    symbol: str,
    interval: str = Query("1h", description="Candle interval: 1m, 5m, 15m, 1h, 4h, 1d"),
    limit: int = Query(200, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    asset_result = await db.execute(select(Asset).where(Asset.symbol == symbol.upper()))
    asset = asset_result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail=f"Asset {symbol} not found")

    result = await db.execute(
        select(Candle)
        .where(Candle.asset_id == asset.id, Candle.interval == interval)
        .order_by(Candle.time.desc())
        .limit(limit)
    )
    candles = result.scalars().all()
    candles.reverse()

    return [
        {
            "time": c.time.isoformat(),
            "open": float(c.open),
            "high": float(c.high),
            "low": float(c.low),
            "close": float(c.close),
            "volume": float(c.volume),
        }
        for c in candles
    ]


@router.get("/ticker/{symbol}")
async def get_ticker(symbol: str, db: AsyncSession = Depends(get_db)):
    asset_result = await db.execute(select(Asset).where(Asset.symbol == symbol.upper()))
    asset = asset_result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail=f"Asset {symbol} not found")

    result = await db.execute(
        select(Candle)
        .where(Candle.asset_id == asset.id, Candle.interval == "1h")
        .order_by(Candle.time.desc())
        .limit(24)
    )
    candles = result.scalars().all()

    if not candles:
        return {"symbol": symbol, "price": None, "change_24h": None}

    latest = candles[0]
    day_ago = candles[-1] if len(candles) >= 24 else candles[-1]
    change_24h = ((float(latest.close) - float(day_ago.open)) / float(day_ago.open) * 100) if day_ago else None

    return {
        "symbol": symbol,
        "price": float(latest.close),
        "open_24h": float(day_ago.open) if day_ago else None,
        "high_24h": max(float(c.high) for c in candles),
        "low_24h": min(float(c.low) for c in candles),
        "volume_24h": sum(float(c.volume) for c in candles),
        "change_24h_pct": change_24h,
        "timestamp": latest.time.isoformat(),
    }
