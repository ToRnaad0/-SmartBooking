
from datetime import datetime, timezone

from decimal import Decimal

from sqlalchemy import select, exists
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Booking, User, Service, Master


# Створити бронювання
async def create_booking(
    session: AsyncSession,
    user_id: int,
    master_id: int,
    service_id: int,
    master_name: str,
    service_name: str,
    service_price: Decimal,
    start_at: datetime,
    end_at: datetime
) -> Booking:

    booking = Booking(
        user_id=user_id,
        master_id=master_id,
        service_id=service_id,
        master_name=master_name,
        service_name=service_name,
        service_price=service_price,
        start_at=start_at,
        end_at=end_at
    )

    session.add(booking)
    await session.flush()

    return booking


# Отримати бронювання за ID
async def get_booking_by_id(
    session: AsyncSession,
    booking_id: int
) -> Booking | None:

    result = await session.execute(
        select(Booking).where(
            Booking.id == booking_id
        )
    )

    return result.scalar_one_or_none()


# Отримати бронювання майстра за часовий проміжок
async def get_master_bookings(
    session: AsyncSession,
    master_id: int,
    start_at: datetime,
    end_at: datetime
) -> list[Booking]:

    result = await session.execute(
        select(Booking).where(
            Booking.master_id == master_id,
            Booking.status == "confirmed",
            Booking.start_at < end_at,
            Booking.end_at > start_at
        )
        .order_by(Booking.start_at)
    )

    return list(result.scalars().all())

# Отримати всі активні бронювання користувача
async def get_user_bookings(
    session: AsyncSession,
    user_id: int
):
    now = datetime.now(timezone.utc)

    result = await session.execute(
        select(Booking)
        .where(
            Booking.user_id == user_id,
            Booking.status == "confirmed",
            Booking.start_at > now
        )
        .order_by(Booking.start_at)
    )

    return result.scalars().all()

# Скасувати бронювання
async def cancel_booking(
    session: AsyncSession,
    booking_id: int
) -> Booking | None:

    booking = await get_booking_by_id(
        session=session,
        booking_id=booking_id
    )

    if booking is None:
        return None

    booking.status = "cancelled"

    await session.flush()

    return booking

# Отримати всі підтверджені бронювання
async def get_all_bookings(
    session: AsyncSession,
    start_at: datetime | None = None,
    end_at: datetime | None = None
) -> list[Booking]:

    query = select(Booking).where(
        Booking.status == "confirmed"
    )

    if start_at is not None:
        query = query.where(
            Booking.start_at >= start_at
        )

    if end_at is not None:
        query = query.where(
            Booking.start_at < end_at
        )

    result = await session.execute(
        query.order_by(Booking.start_at)
    )

    return list(result.scalars().all())

async def get_all_bookings_with_details(
    session: AsyncSession
) -> list[tuple[Booking, User, Service, Master]]:

    query = (
        select(Booking, User, Service, Master)
        .join(User, Booking.user_id == User.id)
        .join(Service, Booking.service_id == Service.id)
        .join(Master, Booking.master_id == Master.id)
        .where(Booking.status == "confirmed")
        .order_by(Booking.start_at)
    )

    result = await session.execute(query)

    return list(result.all())

async def has_bookings_for_service(
    session: AsyncSession,
    service_id: int
) -> bool:
    stmt = select(
        exists().where(
            Booking.service_id == service_id,
            Booking.status.in_(["confirmed", "completed"])
        )
    )
    return bool(await session.scalar(stmt))