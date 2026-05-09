from sqlalchemy import String, Numeric, Boolean, Text, JSON, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.database import Base
from datetime import datetime


class Signal(Base):
    __tablename__ = "signals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False)
    signal: Mapped[str] = mapped_column(String(10), nullable=False)
    confidence: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    final_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    agent_scores: Mapped[dict] = mapped_column(JSON, default={})
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_size_pct: Mapped[float | None] = mapped_column(Numeric(5, 4))
    stop_loss_pct: Mapped[float | None] = mapped_column(Numeric(6, 4))
    take_profit_pct: Mapped[float | None] = mapped_column(Numeric(6, 4))
    risk_level: Mapped[str] = mapped_column(String(10), nullable=False)
    is_executed: Mapped[bool] = mapped_column(Boolean, default=False)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default={})
