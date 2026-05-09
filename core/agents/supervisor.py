"""Supervisor Agent - coordinates all agents and generates final consensus."""
from typing import Any
from datetime import datetime
from core.agents.base import BaseAgent
import structlog

logger = structlog.get_logger()

# Agent weights must sum to 1.0
DEFAULT_WEIGHTS = {
    "TechnicalAnalysisAgent": 0.20,
    "OrderFlowAgent": 0.20,
    "PolymarketAgent": 0.20,
    "SentimentAgent": 0.15,
    "NewsAgent": 0.15,
    "VolatilityAgent": 0.00,  # Informs risk but doesn't vote on direction
    "RiskAgent": 0.10,
}

SIGNAL_VALUES = {"BUY": 1.0, "HOLD": 0.5, "WAIT": 0.5, "SELL": 0.0}


class SupervisorAgent(BaseAgent):
    name = "SupervisorAgent"

    def __init__(self, weights: dict[str, float] | None = None):
        self.weights = weights or DEFAULT_WEIGHTS

    async def analyze(self, symbol: str, context: dict[str, Any]) -> dict:
        agent_outputs = context.get("agent_outputs", [])
        if not agent_outputs:
            return self._build_output("WAIT", 0.5, 0.5, "No agent outputs available", "HIGH")

        try:
            # Risk veto: if Risk agent says WAIT with high confidence, block
            risk_output = next((a for a in agent_outputs if a["agent"] == "RiskAgent"), None)
            if risk_output and risk_output["signal"] == "WAIT" and risk_output["confidence"] > 0.8:
                return self._build_output(
                    "WAIT",
                    risk_output["confidence"],
                    0.1,
                    f"RISK VETO: {risk_output['reasoning']}",
                    "CRITICAL",
                    {
                        "vetoed_by": "RiskAgent",
                        "risk_flags": risk_output.get("supporting_data", {}).get("risk_flags", []),
                        "agent_outputs_summary": self._summarize_outputs(agent_outputs),
                    },
                )

            # Volatility lock: if vol agent says WAIT with critical risk
            vol_output = next((a for a in agent_outputs if a["agent"] == "VolatilityAgent"), None)
            if vol_output and vol_output["signal"] == "WAIT" and vol_output["risk_level"] == "CRITICAL":
                return self._build_output(
                    "WAIT",
                    0.9,
                    0.1,
                    f"VOLATILITY LOCK: {vol_output['reasoning']}",
                    "CRITICAL",
                )

            # Weighted signal aggregation
            weighted_score = 0.0
            total_weight = 0.0
            agent_scores = {}

            for output in agent_outputs:
                agent_name = output["agent"]
                weight = self.weights.get(agent_name, 0)
                if weight == 0:
                    continue

                signal_val = SIGNAL_VALUES.get(output["signal"], 0.5)
                confidence = output.get("confidence", 0.5)
                score = output.get("score", signal_val)

                # Weighted contribution
                contribution = weight * score * confidence
                weighted_score += contribution
                total_weight += weight * confidence
                agent_scores[agent_name] = {
                    "signal": output["signal"],
                    "confidence": output["confidence"],
                    "score": output["score"],
                    "weight": weight,
                    "weighted_contribution": round(contribution, 4),
                }

            final_score = weighted_score / total_weight if total_weight > 0 else 0.5

            # Map score to signal
            if final_score >= 0.65:
                final_signal = "BUY"
                confidence = min(0.95, (final_score - 0.5) * 2)
            elif final_score <= 0.35:
                final_signal = "SELL"
                confidence = min(0.95, (0.5 - final_score) * 2)
            else:
                final_signal = "HOLD"
                confidence = 0.5 + abs(final_score - 0.5)

            # Consensus strength
            buy_votes = sum(1 for o in agent_outputs if o["signal"] == "BUY")
            sell_votes = sum(1 for o in agent_outputs if o["signal"] == "SELL")
            hold_votes = sum(1 for o in agent_outputs if o["signal"] in ("HOLD", "WAIT"))
            total_votes = len(agent_outputs)

            # Position sizing based on confidence
            risk_output_data = risk_output.get("supporting_data", {}) if risk_output else {}
            max_safe_size = risk_output_data.get("max_safe_position_size", 0.05)
            recommended_size = min(max_safe_size, confidence * 0.10)

            # Stop-loss / take-profit from volatility data
            vol_data = vol_output.get("supporting_data", {}) if vol_output else {}
            atr_pct = vol_data.get("atr_pct", 0.02)
            stop_loss_pct = atr_pct * 2.0
            take_profit_pct = atr_pct * 3.0

            # Risk level aggregation
            risk_levels = [o.get("risk_level", "LOW") for o in agent_outputs]
            risk_order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}
            max_risk = max(risk_levels, key=lambda r: risk_order.get(r, 0))

            # Build explanation
            agent_summaries = []
            for output in agent_outputs:
                agent_summaries.append(
                    f"{output['agent']}: {output['signal']} ({output['confidence']:.0%} confidence)"
                )

            explanation = (
                f"SWARM CONSENSUS: {final_signal} with {confidence:.0%} confidence. "
                f"Final score: {final_score:.3f}. "
                f"Vote breakdown: {buy_votes} BUY, {sell_votes} SELL, {hold_votes} HOLD/WAIT "
                f"from {total_votes} agents. "
                f"Agent breakdown: {'; '.join(agent_summaries)}."
            )

            return {
                "agent": self.name,
                "signal": final_signal,
                "confidence": round(confidence, 4),
                "score": round(final_score, 4),
                "reasoning": explanation,
                "risk_level": max_risk,
                "timestamp": datetime.utcnow().isoformat(),
                "supporting_data": {
                    "agent_scores": agent_scores,
                    "vote_breakdown": {
                        "buy": buy_votes,
                        "sell": sell_votes,
                        "hold_wait": hold_votes,
                        "total": total_votes,
                    },
                    "recommended_size_pct": round(recommended_size, 4),
                    "stop_loss_pct": round(stop_loss_pct, 4),
                    "take_profit_pct": round(take_profit_pct, 4),
                },
                "recommended_size_pct": round(recommended_size, 4),
                "stop_loss_pct": round(stop_loss_pct, 4),
                "take_profit_pct": round(take_profit_pct, 4),
            }

        except Exception as e:
            logger.error("supervisor_agent_error", symbol=symbol, error=str(e))
            return self._build_output("WAIT", 0.5, 0.5, f"Supervisor error: {e}", "HIGH")

    def _summarize_outputs(self, outputs: list[dict]) -> dict:
        return {o["agent"]: o["signal"] for o in outputs}
