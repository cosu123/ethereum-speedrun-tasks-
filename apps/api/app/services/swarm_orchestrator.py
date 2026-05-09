"""Swarm Orchestrator - coordinates all agents and persists results."""
import asyncio
from datetime import datetime, timedelta
from typing import Any
import structlog

logger = structlog.get_logger()


class SwarmOrchestrator:
    """Runs all agents in parallel, aggregates results, persists to DB."""

    async def run_analysis(self, symbol: str) -> dict:
        """Full swarm analysis pipeline for a symbol."""
        logger.info("swarm_analysis_start", symbol=symbol)

        context = await self._gather_context(symbol)
        agent_outputs = await self._run_agents(symbol, context)
        consensus = await self._run_supervisor(symbol, agent_outputs, context)

        await self._persist_results(symbol, agent_outputs, consensus)
        await self._broadcast_results(symbol, agent_outputs, consensus)

        logger.info(
            "swarm_analysis_complete",
            symbol=symbol,
            signal=consensus["signal"],
            confidence=consensus["confidence"],
        )
        return consensus

    async def _gather_context(self, symbol: str) -> dict[str, Any]:
        """Fetch all required data for agent analysis."""
        from app.database import AsyncSessionLocal
        from app.models.asset import Asset
        from app.config import settings
        from core.data.binance_collector import BinanceCollector
        from core.data.coingecko_collector import CoinGeckoCollector
        from core.data.polymarket_collector import PolymarketCollector
        from sqlalchemy import select, text

        context: dict[str, Any] = {}

        # Parallel data fetching
        binance = BinanceCollector(settings.binance_api_key, settings.binance_secret)
        coingecko = CoinGeckoCollector(settings.coingecko_api_key)
        polymarket = PolymarketCollector(settings.polymarket_api_key)

        candles_task = asyncio.create_task(binance.fetch_klines(symbol, "1h", 200))
        orderbook_task = asyncio.create_task(binance.fetch_orderbook(symbol))
        ticker_task = asyncio.create_task(binance.fetch_ticker_24h(symbol))
        polymarket_task = asyncio.create_task(polymarket.fetch_crypto_markets())
        fear_greed_task = asyncio.create_task(coingecko.fetch_fear_greed())

        results = await asyncio.gather(
            candles_task, orderbook_task, ticker_task, polymarket_task, fear_greed_task,
            return_exceptions=True,
        )

        context["candles_1h"] = results[0] if not isinstance(results[0], Exception) else []
        context["orderbook"] = results[1] if not isinstance(results[1], Exception) else {}
        context["ticker"] = results[2] if not isinstance(results[2], Exception) else {}
        context["polymarkets"] = results[3] if not isinstance(results[3], Exception) else []
        context["fear_greed"] = results[4] if not isinstance(results[4], Exception) else {}

        await asyncio.gather(binance.close(), coingecko.close(), return_exceptions=True)

        # Load from DB: news and sentiment
        async with AsyncSessionLocal() as db:
            news_result = await db.execute(
                text("""
                    SELECT title, summary, url, source, sentiment_score, sentiment_label, keywords,
                           to_char(time, 'YYYY-MM-DD"T"HH24:MI:SS') as time
                    FROM news_events
                    WHERE time > NOW() - INTERVAL '6 hours'
                    ORDER BY time DESC LIMIT 30
                """)
            )
            context["news"] = [dict(r._mapping) for r in news_result.fetchall()]

            asset_result = await db.execute(select(Asset).where(Asset.symbol == symbol))
            asset = asset_result.scalar_one_or_none()

            if asset:
                sentiment_result = await db.execute(
                    text("""
                        SELECT sentiment_score, sentiment_label, volume, bullish_pct, bearish_pct, neutral_pct
                        FROM sentiment_snapshots
                        WHERE asset_id = :asset_id
                        ORDER BY time DESC LIMIT 1
                    """),
                    {"asset_id": str(asset.id)},
                )
                row = sentiment_result.fetchone()
                if row:
                    context["sentiment"] = dict(row._mapping)

                portfolio_result = await db.execute(
                    text("""
                        SELECT portfolio_value, cash_balance, positions_value,
                               daily_pnl, total_pnl, total_pnl_pct, drawdown_pct
                        FROM pnl_history ORDER BY time DESC LIMIT 1
                    """)
                )
                prow = portfolio_result.fetchone()
                if prow:
                    context["portfolio"] = dict(prow._mapping)

        context["portfolio"] = context.get("portfolio", {
            "portfolio_value": 100000,
            "cash_balance": 100000,
            "positions_value": 0,
            "drawdown_pct": 0,
            "daily_pnl_pct": 0,
            "open_positions": 0,
        })

        return context

    async def _run_agents(self, symbol: str, context: dict) -> list[dict]:
        """Run all specialist agents in parallel."""
        from core.agents.technical import TechnicalAnalysisAgent
        from core.agents.orderflow import OrderFlowAgent
        from core.agents.sentiment import SentimentAgent
        from core.agents.news import NewsAgent
        from core.agents.volatility import VolatilityAgent
        from core.agents.polymarket import PolymarketAgent
        from core.agents.risk import RiskAgent
        from app.config import settings

        risk_agent = RiskAgent(
            max_drawdown_pct=settings.max_daily_drawdown_pct,
            max_position_size_pct=settings.max_position_size_pct,
        )

        agents = [
            TechnicalAnalysisAgent(),
            OrderFlowAgent(),
            SentimentAgent(),
            NewsAgent(),
            VolatilityAgent(),
            PolymarketAgent(),
            risk_agent,
        ]

        tasks = [agent.analyze(symbol, context) for agent in agents]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        outputs = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error("agent_failed", agent=agents[i].name, error=str(result))
                outputs.append({
                    "agent": agents[i].name,
                    "signal": "WAIT",
                    "confidence": 0.2,
                    "score": 0.5,
                    "reasoning": f"Agent failed: {result}",
                    "risk_level": "HIGH",
                    "timestamp": datetime.utcnow().isoformat(),
                    "supporting_data": {},
                })
            else:
                # Provide volatility data to risk context for next pass
                if result["agent"] == "VolatilityAgent":
                    context["volatility_data"] = result.get("supporting_data", {})
                outputs.append(result)

        return outputs

    async def _run_supervisor(
        self, symbol: str, agent_outputs: list[dict], context: dict
    ) -> dict:
        from core.agents.supervisor import SupervisorAgent
        from app.config import settings

        supervisor = SupervisorAgent(weights={
            "TechnicalAnalysisAgent": settings.weight_technical,
            "OrderFlowAgent": settings.weight_orderflow,
            "PolymarketAgent": settings.weight_polymarket,
            "SentimentAgent": settings.weight_sentiment,
            "NewsAgent": settings.weight_news,
            "RiskAgent": settings.weight_risk,
        })

        supervisor_context = {**context, "agent_outputs": agent_outputs}
        return await supervisor.analyze(symbol, supervisor_context)

    async def _persist_results(
        self, symbol: str, agent_outputs: list[dict], consensus: dict
    ):
        from app.database import AsyncSessionLocal
        from app.models.asset import Asset
        from sqlalchemy import select, text

        async with AsyncSessionLocal() as db:
            asset_result = await db.execute(select(Asset).where(Asset.symbol == symbol))
            asset = asset_result.scalar_one_or_none()
            if not asset:
                return

            # Persist individual agent reasoning
            for output in agent_outputs:
                await db.execute(
                    text("""
                        INSERT INTO agent_reasoning
                        (time, agent, asset_id, signal, confidence, score, reasoning, risk_level, supporting_data)
                        VALUES (NOW(), :agent, :asset_id, :signal, :confidence, :score, :reasoning, :risk_level, :supporting_data::jsonb)
                    """),
                    {
                        "agent": output["agent"],
                        "asset_id": str(asset.id),
                        "signal": output["signal"],
                        "confidence": output["confidence"],
                        "score": output["score"],
                        "reasoning": output["reasoning"],
                        "risk_level": output["risk_level"],
                        "supporting_data": str(output.get("supporting_data", {})).replace("'", '"'),
                    },
                )

            # Persist consensus signal
            supporting = consensus.get("supporting_data", {})
            import json
            await db.execute(
                text("""
                    INSERT INTO signals
                    (asset_id, signal, confidence, final_score, agent_scores, explanation,
                     recommended_size_pct, stop_loss_pct, take_profit_pct, risk_level)
                    VALUES (:asset_id, :signal, :confidence, :final_score, :agent_scores::jsonb,
                            :explanation, :recommended_size_pct, :stop_loss_pct, :take_profit_pct, :risk_level)
                """),
                {
                    "asset_id": str(asset.id),
                    "signal": consensus["signal"],
                    "confidence": consensus["confidence"],
                    "final_score": consensus["score"],
                    "agent_scores": json.dumps(supporting.get("agent_scores", {})),
                    "explanation": consensus["reasoning"],
                    "recommended_size_pct": consensus.get("recommended_size_pct"),
                    "stop_loss_pct": consensus.get("stop_loss_pct"),
                    "take_profit_pct": consensus.get("take_profit_pct"),
                    "risk_level": consensus["risk_level"],
                },
            )
            await db.commit()

    async def _broadcast_results(
        self, symbol: str, agent_outputs: list[dict], consensus: dict
    ):
        from app.websockets.manager import manager
        import json

        await manager.broadcast(
            {
                "type": "swarm_consensus",
                "symbol": symbol,
                "consensus": {
                    "signal": consensus["signal"],
                    "confidence": consensus["confidence"],
                    "score": consensus["score"],
                    "risk_level": consensus["risk_level"],
                    "explanation": consensus["reasoning"],
                    "recommended_size_pct": consensus.get("recommended_size_pct"),
                    "stop_loss_pct": consensus.get("stop_loss_pct"),
                    "take_profit_pct": consensus.get("take_profit_pct"),
                    "timestamp": consensus["timestamp"],
                },
                "agents": [
                    {
                        "agent": o["agent"],
                        "signal": o["signal"],
                        "confidence": o["confidence"],
                        "reasoning": o["reasoning"][:200],
                    }
                    for o in agent_outputs
                ],
            },
            topic="agents",
        )

        await manager.broadcast(
            {
                "type": "swarm_consensus",
                "symbol": symbol,
                "signal": consensus["signal"],
                "confidence": consensus["confidence"],
            },
            topic="signals",
        )
