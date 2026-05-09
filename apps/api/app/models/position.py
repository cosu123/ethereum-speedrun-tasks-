from sqlalchemy import String, Numeric, JSON, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.database import Base
from datetime import datetime


class Position(Base):
    __tablename__ = "positions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=False)
    side: Mapped[str] = mapped_column(String(4), nullable=False)
    quantity: Mapped[float] = mapped_column(Numeric(24, 8), nullable=False)
    entry_price: Mapped[float] = mapped_column(Numeric(24, 8), nullable=False)
    exit_price: Mapped[float | None] = mapped_column(Numeric(24, 8))
    current_price: Mapped[float | None] = mapped_column(Numeric(24, 8))
    unrealized_pnl: Mapped[float | None] = mapped_column(Numeric(18, 4))
    realized_pnl: Mapped[float | None] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(10), default="OPEN")
    open_order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("paper_orders.id"))
    close_order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("paper_orders.id"))
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default={})
