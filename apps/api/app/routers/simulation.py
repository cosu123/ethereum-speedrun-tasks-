from fastapi import APIRouter, HTTPException
from app.schemas.signal import SimulationResult

router = APIRouter(prefix="/simulation", tags=["simulation"])


@router.post("/run/{symbol}")
async def run_simulation(
    symbol: str,
    horizon_hours: int = 24,
    iterations: int = 1000,
    simulation_type: str = "monte_carlo",
):
    """Run a probabilistic simulation for a given symbol."""
    from app.services.simulation_engine import SimulationEngine

    engine = SimulationEngine()
    try:
        result = await engine.run(
            symbol=symbol.upper(),
            horizon_hours=horizon_hours,
            iterations=iterations,
            simulation_type=simulation_type,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/latest/{symbol}")
async def get_latest_simulation(symbol: str):
    """Get the most recent simulation result for a symbol."""
    from app.database import AsyncSessionLocal
    from sqlalchemy import text

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            text("""
                SELECT s.*, a.symbol
                FROM simulations s
                JOIN assets a ON s.asset_id = a.id
                WHERE a.symbol = :symbol
                ORDER BY s.time DESC
                LIMIT 1
            """),
            {"symbol": symbol.upper()},
        )
        row = result.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail=f"No simulations found for {symbol}")

    return {
        "id": str(row.id),
        "symbol": row.symbol,
        "simulation_type": row.simulation_type,
        "scenarios": row.scenarios,
        "summary": row.summary,
        "horizon_hours": row.horizon_hours,
        "iterations": row.iterations,
        "timestamp": row.time.isoformat(),
    }
