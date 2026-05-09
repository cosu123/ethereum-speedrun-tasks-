from sqlalchemy import String, Numeric, Integer, Boolean, Text, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.database import Base
from datetime import datetime


class PaperOrder(Base):
    __tablename__ = "paper_orders"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False)
    signal_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("signals.id"))
    order_type: Mapped[str] = mapped_column(String(10), nullable=False)
    side: Mapped[str] = mapped_column(String(4), nullable=False)
    status: Mapped[str] = mapped_column(String(10), default="PENDING")
    quantity: Mapped[float] = mapped_column(Numeric(24, 8), nullable=False)
    limit_price: Mapped[float | None] = mapped_column(Numeric(24, 8))
    fill_price: Mapped[float | None] = mapped_column(Numeric(24, 8))
    fill_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    commission: Mapped[float] = mapped_column(Numeric(24, 8), default=0)
    stop_loss: Mapped[float | None] = mapped_column(Numeric(24, 8))
    take_profit: Mapped[float | None] = mapped_column(Numeric(24, 8))
    simulated_latency_ms: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text)
