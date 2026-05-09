from pydantic import BaseModel, Field
from typing import Literal, Any
from datetime import datetime
import uuid


AgentSignal = Literal["BUY", "SELL", "HOLD", "WAIT"]
RiskLevel = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class AgentOutput(BaseModel):
    agent: str
    signal: AgentSignal
    confidence: float = Field(ge=0.0, le=1.0)
    score: float = Field(ge=0.0, le=1.0)
    reasoning: str
    risk_level: RiskLevel
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    supporting_data: dict[str, Any] = Field(default_factory=dict)
    model_used: str | None = None
    tokens_used: int | None = None


class SwarmConsensus(BaseModel):
    final_signal: AgentSignal
    confidence: float
    final_score: float
    agent_outputs: list[AgentOutput]
    agent_scores: dict[str, float]
    explanation: str
    recommended_size_pct: float | None = None
    stop_loss_pct: float | None = None
    take_profit_pct: float | None = None
    risk_level: RiskLevel
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    asset_symbol: str | None = None
