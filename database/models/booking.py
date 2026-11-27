
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Integer,
    String,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Numeric,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class Booking(Base):

    __tablename__ = "bookings"

    __table_args__ = (
        CheckConstraint(
            "end_at > start_at",
            name="check_booking_time",
        ),

        CheckConstraint(
            "status IN ('confirmed', 'cancelled', 'completed')",
            name="check_booking_status",
        ),

        CheckConstraint(
            "status != 'confirmed' OR master_id IS NOT NULL",
            name="check_confirmed_booking_master",
        ),

        {
            "comment": "Booking history with master and service snapshots"
        },
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    master_id: Mapped[int | None] = mapped_column(
        ForeignKey("masters.id", ondelete="SET NULL"),
        nullable=True,
    )

    service_id: Mapped[int | None] = mapped_column(
        ForeignKey("services.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Історичні дані майстра та послуги
    master_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )

    service_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )

    service_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="confirmed",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
