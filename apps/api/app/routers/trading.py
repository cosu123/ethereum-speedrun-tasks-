from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models.paper_order import PaperOrder
from app.models.position import Position
from app.schemas.trading import PaperOrderCreate, PaperOrderSchema, PositionSchema, PortfolioStats
from app.config import settings
from datetime import datetime
import uuid

router = APIRouter(prefix="/trading", tags=["paper-trading"])


@router.get("/portfolio", response_model=PortfolioStats)
async def get_portfolio(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import text

    result = await db.execute(
        text("""
            SELECT portfolio_value, cash_balance, positions_value,
                   daily_pnl, total_pnl, total_pnl_pct, drawdown_pct,
                   win_rate, sharpe_ratio, profit_factor, total_trades
            FROM pnl_history
            ORDER BY time DESC
            LIMIT 1
        """)
    )
    row = result.fetchone()

    open_pos_result = await db.execute(
        select(func.count(Position.id)).where(Position.status == "OPEN")
    )
    open_positions = open_pos_result.scalar() or 0

    if row:
        return PortfolioStats(
            portfolio_value=float(row.portfolio_value),
            cash_balance=float(row.cash_balance),
            positions_value=float(row.positions_value),
            daily_pnl=float(row.daily_pnl or 0),
            total_pnl=float(row.total_pnl or 0),
            total_pnl_pct=float(row.total_pnl_pct or 0),
            drawdown_pct=float(row.drawdown_pct or 0),
            win_rate=float(row.win_rate or 0),
            sharpe_ratio=float(row.sharpe_ratio or 0),
            profit_factor=float(row.profit_factor or 0),
            total_trades=int(row.total_trades or 0),
            open_positions=open_positions,
        )

    return PortfolioStats(
        portfolio_value=settings.paper_trading_initial_balance,
        cash_balance=settings.paper_trading_initial_balance,
        positions_value=0,
        daily_pnl=0,
        total_pnl=0,
        total_pnl_pct=0,
        drawdown_pct=0,
        win_rate=0,
        sharpe_ratio=0,
        profit_factor=0,
        total_trades=0,
        open_positions=0,
    )


@router.get("/positions")
async def get_positions(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Position).where(Position.status == "OPEN").order_by(Position.created_at.desc())
    )
    positions = result.scalars().all()
    return [
        {
            "id": str(p.id),
            "asset_id": str(p.asset_id),
            "side": p.side,
            "quantity": float(p.quantity),
            "entry_price": float(p.entry_price),
            "current_price": float(p.current_price) if p.current_price else None,
            "unrealized_pnl": float(p.unrealized_pnl) if p.unrealized_pnl else None,
            "status": p.status,
            "created_at": p.created_at.isoformat(),
        }
        for p in positions
    ]


@router.get("/orders")
async def get_orders(limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PaperOrder).order_by(PaperOrder.created_at.desc()).limit(limit)
    )
    orders = result.scalars().all()
    return [
        {
            "id": str(o.id),
            "asset_id": str(o.asset_id),
            "order_type": o.order_type,
            "side": o.side,
            "status": o.status,
            "quantity": float(o.quantity),
            "fill_price": float(o.fill_price) if o.fill_price else None,
            "commission": float(o.commission),
            "created_at": o.created_at.isoformat(),
            "fill_time": o.fill_time.isoformat() if o.fill_time else None,
        }
        for o in orders
    ]


@router.get("/pnl-history")
async def get_pnl_history(limit: int = 168, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import text

    result = await db.execute(
        text("""
            SELECT time, portfolio_value, daily_pnl, total_pnl, total_pnl_pct, drawdown_pct
            FROM pnl_history
            ORDER BY time DESC
            LIMIT :limit
        """),
        {"limit": limit},
    )
    rows = result.fetchall()
    rows.reverse()
    return [
        {
            "time": r.time.isoformat(),
            "portfolio_value": float(r.portfolio_value),
            "daily_pnl": float(r.daily_pnl or 0),
            "total_pnl": float(r.total_pnl or 0),
            "total_pnl_pct": float(r.total_pnl_pct or 0),
            "drawdown_pct": float(r.drawdown_pct or 0),
        }
        for r in rows
    ]
