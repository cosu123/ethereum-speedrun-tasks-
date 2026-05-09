"""Celery tasks for simulation engine."""
from app.celery_app import celery_app
import structlog

logger = structlog.get_logger()

SYMBOLS = ["ETHUSDT", "BTCUSDT"]


def run_async(coro):
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="app.tasks.simulation.run_scheduled_simulation", bind=True, max_retries=2)
def run_scheduled_simulation(self):
    """Run Monte Carlo simulations for watched symbols."""
    async def _run():
        from app.services.simulation_engine import SimulationEngine
        engine = SimulationEngine()

        for symbol in SYMBOLS:
            try:
                result = await engine.run(symbol=symbol, horizon_hours=24, iterations=500)
                logger.info(
                    "simulation_complete",
                    symbol=symbol,
                    mean_return=result["mean_return_pct"],
                    prob_positive=result["probability_positive"],
                )
            except Exception as e:
                logger.warning("simulation_failed", symbol=symbol, error=str(e))

    try:
        run_async(_run())
    except Exception as exc:
        logger.error("simulation_task_failed", error=str(exc))
        raise self.retry(exc=exc, countdown=120)
