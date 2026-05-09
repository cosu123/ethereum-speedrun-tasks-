from pydantic import BaseModel, Field
from datetime import datetime
import uuid


class SignalCreate(BaseModel):
    asset_id: uuid.UUID
    signal: str
    confidence: float = Field(ge=0, le=1)
    final_score: float = Field(ge=0, le=1)
    agent_scores: dict[str, float] = {}
    explanation: str
    recommended_size_pct: float | None = None
    stop_loss_pct: float | None = None
    take_profit_pct: float | None = None
    risk_level: str


class SignalSchema(SignalCreate):
    id: uuid.UUID
    time: datetime
    is_executed: bool = False

    class Config:
        from_attributes = True


class SimulationScenario(BaseModel):
    name: str
    probability: float
    expected_return_pct: float
    description: str
    action: str
    parameters: dict = {}


class SimulationResult(BaseModel):
    asset_symbol: str
    simulation_type: str
    horizon_hours: int
    scenarios: list[SimulationScenario]
    mean_return_pct: float
    std_return_pct: float
    var_95_pct: float
    cvar_95_pct: float
    best_case_pct: float
    worst_case_pct: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
