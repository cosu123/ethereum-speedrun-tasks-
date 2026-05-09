"""Base agent interface for the SWARM TERMINAL."""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any
import structlog

logger = structlog.get_logger()


class BaseAgent(ABC):
    name: str = "BaseAgent"

    @abstractmethod
    async def analyze(self, symbol: str, context: dict[str, Any]) -> dict:
        """
        Analyze market data and return AgentOutput-compatible dict.

        Returns:
            {
                "agent": str,
                "signal": "BUY" | "SELL" | "HOLD" | "WAIT",
                "confidence": float (0-1),
                "score": float (0-1),
                "reasoning": str,
                "risk_level": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",
                "timestamp": datetime,
                "supporting_data": dict,
            }
        """

    def _build_output(
        self,
        signal: str,
        confidence: float,
        score: float,
        reasoning: str,
        risk_level: str,
        supporting_data: dict | None = None,
    ) -> dict:
        return {
            "agent": self.name,
            "signal": signal,
            "confidence": round(max(0.0, min(1.0, confidence)), 4),
            "score": round(max(0.0, min(1.0, score)), 4),
            "reasoning": reasoning,
            "risk_level": risk_level,
            "timestamp": datetime.utcnow().isoformat(),
            "supporting_data": supporting_data or {},
        }

    def _safe_float(self, val: Any, default: float = 0.0) -> float:
        try:
            return float(val)
        except (TypeError, ValueError):
            return default
