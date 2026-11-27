
from decimal import Decimal

from sqlalchemy import select, exists, delete

from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Service, Booking

from database.models.master_service import master_services


# A. Отримати всі активні послуги
async def get_active_services(
    session: AsyncSession
) -> list[Service]:

    stmt = select(Service).where(Service.is_active.is_(True))

    result = await session.scalars(stmt)

    return list(result.all())


# B. Отримати послугу за ID
async def get_service_by_id(
    session: AsyncSession,
    service_id: int
) -> Service | None:

    stmt = select(Service).where(Service.id == service_id)

    result = await session.scalar(stmt)

    return result


# C. Створити послугу
async def create_service(
    session: AsyncSession,
    name: str,
    description: str | None,
    price: Decimal,
    duration_minutes: int
) -> Service:

    service = Service(
        name=name,
        description=description,
        price=price,
        duration_minutes=duration_minutes
    )

    session.add(service)

    await session.flush()

    return service


async def get_all_services(
    session: AsyncSession
) -> list[Service]:

    query = select(Service).order_by(Service.id)

    result = await session.execute(query)

    return list(result.scalars().all())


async def update_service(
    session: AsyncSession,
    service_id: int,
    name: str,
    description: str | None,
    price: Decimal,
    duration_minutes: int
) -> Service | None:

    service = await get_service_by_id(
        session=session,
        service_id=service_id
    )

    if service is None:
        return None

    service.name = name
    service.description = description
    service.price = price
    service.duration_minutes = duration_minutes

    await session.flush()

    return service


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


async def delete_service(
    session: AsyncSession,
    service_id: int
) -> Service | None:

    service = await get_service_by_id(
        session=session,
        service_id=service_id
    )

    if service is None:
        return None

    # Перевіряємо наявність будь-яких бронювань
    has_bookings = await session.scalar(
        select(
            exists().where(
                Booking.service_id == service_id,
                Booking.status.in_(["confirmed", "completed"])
            )
        )
    )

    if has_bookings:
        return None

    # Видаляємо зв'язки послуги з майстрами
    await session.execute(
        delete(master_services).where(
            master_services.c.service_id == service_id
        )
    )

    # Видаляємо саму послугу
    await session.delete(service)

    await session.flush()

    return service


async def update_service_masters(
    session: AsyncSession,
    service_id: int,
    master_ids: list[int]
) -> bool:

    service = await get_service_by_id(
        session=session,
        service_id=service_id
    )

    if service is None:
        return False

    # Видаляємо поточні зв'язки
    await session.execute(
        delete(master_services).where(
            master_services.c.service_id == service_id
        )
    )

    # Додаємо нові зв'язки
    if master_ids:
        await session.execute(
            master_services.insert().values([
                {
                    "service_id": service_id,
                    "master_id": master_id
                }
                for master_id in master_ids
            ])
        )

    await session.flush()

    return True