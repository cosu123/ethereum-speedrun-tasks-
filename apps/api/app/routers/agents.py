from fastapi import APIRouter, HTTPException, BackgroundTasks
from app.schemas.agent import AgentOutput, SwarmConsensus
from typing import Optional
import uuid

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("/status")
async def get_agents_status():
    """Return the current status of all agents in the swarm."""
    agents = [
        "TechnicalAnalysisAgent",
        "OrderFlowAgent",
        "PolymarketAgent",
        "SentimentAgent",
        "NewsAgent",
        "VolatilityAgent",
        "RiskAgent",
        "SupervisorAgent",
    ]
    return {
        "agents": [
            {
                "name": agent,
                "status": "ready",
                "last_run": None,
                "last_signal": None,
            }
            for agent in agents
        ],
        "swarm_active": True,
    }


@router.post("/analyze/{symbol}")
async def trigger_analysis(
    symbol: str,
    background_tasks: BackgroundTasks,
):
    """Trigger a full swarm analysis for a given symbol."""
    from app.services.swarm_orchestrator import SwarmOrchestrator

    orchestrator = SwarmOrchestrator()
    background_tasks.add_task(orchestrator.run_analysis, symbol.upper())

    return {
        "status": "analysis_queued",
        "symbol": symbol.upper(),
        "message": "Swarm analysis triggered. Results will be broadcast via WebSocket.",
    }


@router.get("/reasoning/{symbol}")
async def get_latest_reasoning(symbol: str, limit: int = 10):
    """Get latest agent reasoning for a symbol."""
    from app.database import AsyncSessionLocal
    from sqlalchemy import text

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            text("""
                SELECT ar.agent, ar.signal, ar.confidence, ar.score, ar.reasoning,
                       ar.risk_level, ar.time, ar.supporting_data
                FROM agent_reasoning ar
                JOIN assets a ON ar.asset_id = a.id
                WHERE a.symbol = :symbol
                ORDER BY ar.time DESC
                LIMIT :limit
            """),
            {"symbol": symbol.upper(), "limit": limit},
        )
        rows = result.fetchall()

    return [
        {
            "agent": r.agent,
            "signal": r.signal,
            "confidence": float(r.confidence),
            "score": float(r.score),
            "reasoning": r.reasoning,
            "risk_level": r.risk_level,
            "timestamp": r.time.isoformat(),
            "supporting_data": r.supporting_data,
        }
        for r in rows
    ]


@router.get("/consensus/{symbol}")
async def get_latest_consensus(symbol: str):
    """Get the latest swarm consensus signal for a symbol."""
    from app.database import AsyncSessionLocal
    from sqlalchemy import text

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            text("""
                SELECT s.*, a.symbol
                FROM signals s
                JOIN assets a ON s.asset_id = a.id
                WHERE a.symbol = :symbol
                ORDER BY s.time DESC
                LIMIT 1
            """),
            {"symbol": symbol.upper()},
        )
        row = result.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail=f"No signals found for {symbol}")

    return {
        "id": str(row.id),
        "symbol": row.symbol,
        "signal": row.signal,
        "confidence": float(row.confidence),
        "final_score": float(row.final_score),
        "agent_scores": row.agent_scores,
        "explanation": row.explanation,
        "recommended_size_pct": float(row.recommended_size_pct) if row.recommended_size_pct else None,
        "stop_loss_pct": float(row.stop_loss_pct) if row.stop_loss_pct else None,
        "take_profit_pct": float(row.take_profit_pct) if row.take_profit_pct else None,
        "risk_level": row.risk_level,
        "timestamp": row.time.isoformat(),
    }
