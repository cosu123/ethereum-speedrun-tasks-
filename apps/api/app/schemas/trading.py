from pydantic import BaseModel, Field
from datetime import datetime
import uuid


class PaperOrderCreate(BaseModel):
    asset_id: uuid.UUID
    signal_id: uuid.UUID | None = None
    order_type: str = "MARKET"
    side: str
    quantity: float
    limit_price: float | None = None
    stop_loss: float | None = None
    take_profit: float | None = None


class PaperOrderSchema(PaperOrderCreate):
    id: uuid.UUID
    created_at: datetime
    status: str
    fill_price: float | None = None
    fill_time: datetime | None = None
    commission: float = 0
    simulated_latency_ms: int | None = None

    class Config:
        from_attributes = True


class PositionSchema(BaseModel):
    id: uuid.UUID
    created_at: datetime
    closed_at: datetime | None = None
    asset_id: uuid.UUID
    side: str
    quantity: float
    entry_price: float
    exit_price: float | None = None
    current_price: float | None = None
    unrealized_pnl: float | None = None
    realized_pnl: float | None = None
    status: str

    class Config:
        from_attributes = True


class PortfolioStats(BaseModel):
    portfolio_value: float
    cash_balance: float
    positions_value: float
    daily_pnl: float
    total_pnl: float
    total_pnl_pct: float
    drawdown_pct: float
    win_rate: float
    sharpe_ratio: float
    profit_factor: float
    total_trades: int
    open_positions: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)
