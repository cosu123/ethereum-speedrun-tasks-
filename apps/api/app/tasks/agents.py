"""Celery tasks for agent orchestration and paper trading."""
from app.celery_app import celery_app
import structlog

logger = structlog.get_logger()

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]


def run_async(coro):
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="app.tasks.agents.run_swarm_analysis", bind=True, max_retries=2)
def run_swarm_analysis(self, symbol: str = "ETHUSDT"):
    """Run full swarm analysis for a symbol."""
    async def _run():
        from app.services.swarm_orchestrator import SwarmOrchestrator
        orchestrator = SwarmOrchestrator()
        consensus = await orchestrator.run_analysis(symbol)

        # Auto-execute paper trade if confidence is high enough
        if consensus["signal"] in ("BUY", "SELL") and consensus["confidence"] > 0.65:
            from core.execution.paper_trader import PaperTradingEngine
            from app.config import settings
            from app.database import AsyncSessionLocal
            from sqlalchemy import text

            trader = PaperTradingEngine(settings.paper_trading_initial_balance)

            # Get current price
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    text("SELECT close FROM candles WHERE interval = '1h' ORDER BY time DESC LIMIT 1")
                )
                row = result.fetchone()
                current_price = float(row.close) if row else None

            if current_price:
                await trader.execute_signal(
                    symbol=symbol,
                    signal=consensus["signal"],
                    confidence=consensus["confidence"],
                    recommended_size_pct=consensus.get("recommended_size_pct", 0.05),
                    stop_loss_pct=consensus.get("stop_loss_pct", 0.02),
                    take_profit_pct=consensus.get("take_profit_pct", 0.04),
                    current_price=current_price,
                )

        return consensus

    try:
        return run_async(_run())
    except Exception as exc:
        logger.error("swarm_analysis_task_failed", symbol=symbol, error=str(exc))
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="app.tasks.agents.update_paper_positions", bind=True, max_retries=3)
def update_paper_positions(self):
    """Update all open paper positions with current prices."""
    async def _update():
        from core.execution.paper_trader import PaperTradingEngine
        from core.data.binance_collector import BinanceCollector
        from app.config import settings

        collector = BinanceCollector(settings.binance_api_key, settings.binance_secret)
        trader = PaperTradingEngine(settings.paper_trading_initial_balance)

        for symbol in SYMBOLS:
            try:
                ticker = await collector.fetch_ticker_24h(symbol)
                if ticker and ticker.get("price"):
                    await trader.update_positions(symbol, ticker["price"])
            except Exception as e:
                logger.warning("update_positions_error", symbol=symbol, error=str(e))

        await collector.close()

    try:
        run_async(_update())
    except Exception as exc:
        logger.error("update_positions_failed", error=str(exc))
        raise self.retry(exc=exc, countdown=15)
