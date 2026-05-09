"""Paper Trading Engine - simulates order execution, tracks PnL."""
import asyncio
import random
from datetime import datetime
from typing import Any
import structlog

logger = structlog.get_logger()

COMMISSION_RATE = 0.001  # 0.1% taker fee (Binance)
SLIPPAGE_BPS = 2         # 2 basis points average slippage


class PaperTradingEngine:
    """
    Simulates order execution with realistic:
    - commission fees
    - simulated latency
    - slippage modeling
    - position management
    - PnL tracking
    """

    def __init__(self, initial_balance: float = 100_000.0):
        self.initial_balance = initial_balance

    async def execute_signal(
        self, symbol: str, signal: str, confidence: float,
        recommended_size_pct: float, stop_loss_pct: float, take_profit_pct: float,
        current_price: float, signal_id: str | None = None,
    ) -> dict:
        """Execute a paper trade based on a swarm signal."""
        from app.database import AsyncSessionLocal
        from app.models.asset import Asset
        from sqlalchemy import select, text
        import uuid
        import json

        if signal not in ("BUY", "SELL"):
            return {"status": "skipped", "reason": f"Signal {signal} is not actionable"}

        async with AsyncSessionLocal() as db:
            asset_result = await db.execute(select(Asset).where(Asset.symbol == symbol))
            asset = asset_result.scalar_one_or_none()
            if not asset:
                return {"status": "error", "reason": "Asset not found"}

            # Get current portfolio state
            portfolio_row = await db.execute(
                text("SELECT cash_balance, portfolio_value FROM pnl_history ORDER BY time DESC LIMIT 1")
            )
            prow = portfolio_row.fetchone()
            cash_balance = float(prow.cash_balance) if prow else self.initial_balance

            # Check if we already have an open position for this asset
            existing_position = await db.execute(
                text("""
                    SELECT id, side, quantity, entry_price FROM positions
                    WHERE asset_id = :asset_id AND status = 'OPEN'
                    LIMIT 1
                """),
                {"asset_id": str(asset.id)},
            )
            existing = existing_position.fetchone()

            # Avoid duplicate positions in same direction
            if existing and existing.side == signal:
                return {"status": "skipped", "reason": f"Already have {signal} position for {symbol}"}

            # Calculate position size
            position_size_usd = cash_balance * recommended_size_pct * confidence
            quantity = position_size_usd / current_price

            if position_size_usd < 10:
                return {"status": "skipped", "reason": "Position size too small"}

            # Simulate execution latency (5-50ms)
            latency_ms = random.randint(5, 50)
            await asyncio.sleep(latency_ms / 1000)

            # Simulate slippage
            slippage = (random.uniform(0, SLIPPAGE_BPS) / 10000)
            fill_price = current_price * (1 + slippage if signal == "BUY" else 1 - slippage)
            commission = fill_price * quantity * COMMISSION_RATE

            # Create paper order
            order_id = str(uuid.uuid4())
            await db.execute(
                text("""
                    INSERT INTO paper_orders
                    (id, asset_id, signal_id, order_type, side, status, quantity,
                     fill_price, fill_time, commission, stop_loss, take_profit, simulated_latency_ms)
                    VALUES (:id, :asset_id, :signal_id, 'MARKET', :side, 'FILLED', :quantity,
                            :fill_price, NOW(), :commission, :stop_loss, :take_profit, :latency_ms)
                """),
                {
                    "id": order_id,
                    "asset_id": str(asset.id),
                    "signal_id": signal_id,
                    "side": signal,
                    "quantity": quantity,
                    "fill_price": fill_price,
                    "commission": commission,
                    "stop_loss": fill_price * (1 - stop_loss_pct) if signal == "BUY" else fill_price * (1 + stop_loss_pct),
                    "take_profit": fill_price * (1 + take_profit_pct) if signal == "BUY" else fill_price * (1 - take_profit_pct),
                    "latency_ms": latency_ms,
                },
            )

            # Close existing opposite position if any
            if existing:
                realized_pnl = self._calc_pnl(existing.side, existing.entry_price, fill_price, existing.quantity)
                await db.execute(
                    text("""
                        UPDATE positions SET status = 'CLOSED', exit_price = :exit_price,
                        realized_pnl = :realized_pnl, closed_at = NOW(), close_order_id = :order_id
                        WHERE id = :pos_id
                    """),
                    {
                        "exit_price": fill_price,
                        "realized_pnl": realized_pnl,
                        "order_id": order_id,
                        "pos_id": str(existing.id),
                    },
                )

            # Create new position
            pos_id = str(uuid.uuid4())
            await db.execute(
                text("""
                    INSERT INTO positions
                    (id, asset_id, side, quantity, entry_price, current_price, status, open_order_id)
                    VALUES (:id, :asset_id, :side, :quantity, :entry_price, :current_price, 'OPEN', :order_id)
                """),
                {
                    "id": pos_id,
                    "asset_id": str(asset.id),
                    "side": signal,
                    "quantity": quantity,
                    "entry_price": fill_price,
                    "current_price": fill_price,
                    "order_id": order_id,
                },
            )

            await db.commit()

        result = {
            "status": "executed",
            "order_id": order_id,
            "position_id": pos_id,
            "symbol": symbol,
            "side": signal,
            "quantity": round(quantity, 6),
            "fill_price": round(fill_price, 4),
            "position_size_usd": round(position_size_usd, 2),
            "commission": round(commission, 4),
            "latency_ms": latency_ms,
            "timestamp": datetime.utcnow().isoformat(),
        }

        logger.info("paper_order_executed", **{k: v for k, v in result.items() if k != "timestamp"})
        return result

    async def update_positions(self, symbol: str, current_price: float):
        """Update unrealized PnL for open positions."""
        from app.database import AsyncSessionLocal
        from app.models.asset import Asset
        from sqlalchemy import select, text

        async with AsyncSessionLocal() as db:
            asset_result = await db.execute(select(Asset).where(Asset.symbol == symbol))
            asset = asset_result.scalar_one_or_none()
            if not asset:
                return

            positions_result = await db.execute(
                text("""
                    SELECT id, side, quantity, entry_price, stop_loss, take_profit
                    FROM positions
                    WHERE asset_id = :asset_id AND status = 'OPEN'
                """),
                {"asset_id": str(asset.id)},
            )
            positions = positions_result.fetchall()

            for pos in positions:
                unrealized_pnl = self._calc_pnl(pos.side, pos.entry_price, current_price, pos.quantity)

                # Check stop-loss / take-profit
                should_close = False
                close_reason = ""

                if pos.stop_loss and pos.side == "BUY" and current_price <= float(pos.stop_loss):
                    should_close = True
                    close_reason = "stop_loss"
                elif pos.stop_loss and pos.side == "SELL" and current_price >= float(pos.stop_loss):
                    should_close = True
                    close_reason = "stop_loss"
                elif pos.take_profit and pos.side == "BUY" and current_price >= float(pos.take_profit):
                    should_close = True
                    close_reason = "take_profit"
                elif pos.take_profit and pos.side == "SELL" and current_price <= float(pos.take_profit):
                    should_close = True
                    close_reason = "take_profit"

                if should_close:
                    await db.execute(
                        text("""
                            UPDATE positions
                            SET status = 'CLOSED', exit_price = :price,
                                realized_pnl = :pnl, closed_at = NOW(),
                                current_price = :price
                            WHERE id = :pos_id
                        """),
                        {"price": current_price, "pnl": unrealized_pnl, "pos_id": str(pos.id)},
                    )
                    logger.info("position_closed", position_id=str(pos.id), reason=close_reason, pnl=unrealized_pnl)
                else:
                    await db.execute(
                        text("""
                            UPDATE positions SET current_price = :price, unrealized_pnl = :pnl
                            WHERE id = :pos_id
                        """),
                        {"price": current_price, "pnl": unrealized_pnl, "pos_id": str(pos.id)},
                    )

            await db.commit()
            await self._update_pnl_snapshot(db, symbol)

    async def _update_pnl_snapshot(self, db, symbol: str):
        """Recalculate and store portfolio PnL snapshot."""
        from sqlalchemy import text
        import math

        positions_result = await db.execute(
            text("""
                SELECT COALESCE(SUM(quantity * current_price), 0) as positions_value,
                       COALESCE(SUM(realized_pnl), 0) as realized_pnl
                FROM positions
                WHERE status = 'OPEN'
            """)
        )
        pos_row = positions_result.fetchone()
        positions_value = float(pos_row.positions_value or 0)

        # Get cash balance (initial - spent on open positions + realized gains)
        trades_result = await db.execute(
            text("""
                SELECT COALESCE(SUM(
                    CASE side WHEN 'BUY' THEN -(fill_price * quantity + commission)
                    ELSE (fill_price * quantity - commission) END
                ), 0) as net_cash_flow
                FROM paper_orders WHERE status = 'FILLED'
            """)
        )
        cash_row = trades_result.fetchone()
        net_cash = float(cash_row.net_cash_flow or 0)
        cash_balance = self.initial_balance + net_cash

        portfolio_value = cash_balance + positions_value
        total_pnl = portfolio_value - self.initial_balance
        total_pnl_pct = total_pnl / self.initial_balance * 100

        # High-water mark for drawdown
        hwm_result = await db.execute(
            text("SELECT MAX(portfolio_value) as hwm FROM pnl_history")
        )
        hwm_row = hwm_result.fetchone()
        hwm = float(hwm_row.hwm or self.initial_balance)
        drawdown_pct = min(0, (portfolio_value - hwm) / hwm * 100)

        # Win rate
        trades_stats = await db.execute(
            text("""
                SELECT
                    COUNT(*) FILTER (WHERE realized_pnl > 0) as wins,
                    COUNT(*) FILTER (WHERE realized_pnl IS NOT NULL) as total
                FROM positions WHERE status = 'CLOSED'
            """)
        )
        stats_row = trades_stats.fetchone()
        wins = int(stats_row.wins or 0)
        total = int(stats_row.total or 0)
        win_rate = wins / total if total > 0 else 0

        await db.execute(
            text("""
                INSERT INTO pnl_history
                (time, portfolio_value, cash_balance, positions_value, total_pnl, total_pnl_pct,
                 drawdown_pct, win_rate, total_trades)
                VALUES (NOW(), :portfolio_value, :cash_balance, :positions_value, :total_pnl,
                        :total_pnl_pct, :drawdown_pct, :win_rate, :total_trades)
            """),
            {
                "portfolio_value": portfolio_value,
                "cash_balance": cash_balance,
                "positions_value": positions_value,
                "total_pnl": total_pnl,
                "total_pnl_pct": total_pnl_pct,
                "drawdown_pct": drawdown_pct,
                "win_rate": win_rate,
                "total_trades": total,
            },
        )
        await db.commit()

    def _calc_pnl(self, side: str, entry: float, current: float, qty: float) -> float:
        entry, current, qty = float(entry), float(current), float(qty)
        if side == "BUY":
            return (current - entry) * qty
        else:
            return (entry - current) * qty
