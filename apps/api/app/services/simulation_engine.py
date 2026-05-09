"""Simulation engine service."""
import structlog

logger = structlog.get_logger()


class SimulationEngine:
    async def run(
        self,
        symbol: str,
        horizon_hours: int = 24,
        iterations: int = 1000,
        simulation_type: str = "monte_carlo",
    ) -> dict:
        from app.database import AsyncSessionLocal
        from app.models.asset import Asset
        from core.simulation.monte_carlo import MonteCarloEngine
        from sqlalchemy import select, text
        import json

        async with AsyncSessionLocal() as db:
            asset_result = await db.execute(select(Asset).where(Asset.symbol == symbol))
            asset = asset_result.scalar_one_or_none()
            if not asset:
                raise ValueError(f"Asset {symbol} not found")

            result = await db.execute(
                text("""
                    SELECT close FROM candles
                    WHERE asset_id = :asset_id AND interval = '1h'
                    ORDER BY time DESC LIMIT 200
                """),
                {"asset_id": str(asset.id)},
            )
            rows = result.fetchall()

        if len(rows) < 30:
            raise ValueError(f"Insufficient price data for {symbol}: {len(rows)} candles")

        prices = [float(r.close) for r in reversed(rows)]

        engine = MonteCarloEngine(iterations=iterations)
        sim_result = engine.run(prices, horizon_hours=horizon_hours)
        sim_result["asset_symbol"] = symbol
        sim_result["simulation_type"] = simulation_type

        # Persist
        async with AsyncSessionLocal() as db:
            await db.execute(
                text("""
                    INSERT INTO simulations (asset_id, simulation_type, scenarios, summary, horizon_hours, iterations)
                    VALUES (:asset_id, :simulation_type, :scenarios::jsonb, :summary::jsonb, :horizon_hours, :iterations)
                """),
                {
                    "asset_id": str(asset.id),
                    "simulation_type": simulation_type,
                    "scenarios": json.dumps(sim_result["scenarios"]),
                    "summary": json.dumps({
                        "mean_return_pct": sim_result["mean_return_pct"],
                        "std_return_pct": sim_result["std_return_pct"],
                        "var_95_pct": sim_result["var_95_pct"],
                        "probability_positive": sim_result["probability_positive"],
                        "current_price": sim_result["current_price"],
                    }),
                    "horizon_hours": horizon_hours,
                    "iterations": iterations,
                },
            )
            await db.commit()

        # Broadcast
        from app.websockets.manager import manager
        await manager.broadcast(
            {"type": "simulation_result", "symbol": symbol, "data": sim_result},
            topic="global",
        )

        return sim_result
