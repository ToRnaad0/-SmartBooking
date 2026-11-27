from sqlalchemy import insert, select, delete, exists

from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Master, Booking, MasterSchedule
from database.models.master_service import master_services
from database.repositories.service import get_service_by_id

# A. Отримати всіх активних майстрів
async def get_active_masters(
    session: AsyncSession
) -> list[Master]:

    stmt = select(Master).where(
        Master.is_active.is_(True)
    )

    result = await session.scalars(stmt)

    return list(result.all())


# B. Отримати майстра за ID
async def get_master_by_id(
    session: AsyncSession,
    master_id: int
) -> Master | None:

    stmt = select(Master).where(
        Master.id == master_id
    )

    result = await session.scalar(stmt)

    return result


# C. Отримати майстрів за послугою
async def get_masters_by_service(
    session: AsyncSession,
    service_id: int
) -> list[Master]:

    stmt = (
        select(Master)
        .join(master_services)
        .where(
            master_services.c.service_id == service_id,
            Master.is_active.is_(True)
        )
    )

    result = await session.scalars(stmt)

    return list(result.unique().all())


async def create_master(
    session: AsyncSession,
    name: str,
    description: str | None,
    phone: str | None
) -> Master:

    master = Master(
        name=name,
        description=description,
        phone=phone
    )

    session.add(master)

    await session.flush()

    return master


async def get_all_masters(
    session: AsyncSession
) -> list[Master]:

    stmt = select(Master).order_by(Master.id.asc())

    result = await session.scalars(stmt)

    return list(result.all())

async def update_master(
    session: AsyncSession,
    master_id: int,
    name: str,
    description: str | None,
    phone: str | None
) -> Master | None:

    master = await get_master_by_id(
        session=session,
        master_id=master_id
    )

    if master is None:
        return None

    master.name = name
    master.description = description
    master.phone = phone

    await session.flush()

    return master

async def update_master_status(
    session: AsyncSession,
    master_id: int,
    is_active: bool
) -> Master | None:

    master = await get_master_by_id(
        session=session,
        master_id=master_id
    )

    if master is None:
        return None

    master.is_active = is_active

    await session.flush()

    return master

async def assign_masters_to_service(
    session: AsyncSession,
    service_id: int,
    master_ids: list[int]
) -> None:

    if not master_ids:
        return

    stmt = insert(master_services).values([
        {
            "master_id": master_id,
            "service_id": service_id
        }
        for master_id in set(master_ids)
    ])

    await session.execute(stmt)
    await session.flush()

async def delete_master(
    session: AsyncSession,
    master_id: int
) -> bool:
    """
    Видаляє майстра, якщо в нього немає жодного бронювання.
    Разом із майстром видаляються його графік та зв'язки з послугами.
    """

    master = await get_master_by_id(
        session=session,
        master_id=master_id
    )

    if master is None:
        return False

    # Перевіряємо наявність будь-яких бронювань
    has_bookings = await session.scalar(
        select(
            exists().where(
                Booking.master_id == master_id,
                Booking.status.in_(["confirmed", "completed"])
            )
        )
    )

    if has_bookings:
        return False

    # Видаляємо графік майстра
    await session.execute(
        delete(MasterSchedule).where(
            MasterSchedule.master_id == master_id
        )
    )

    # Видаляємо зв'язки майстра з послугами
    await session.execute(
        delete(master_services).where(
            master_services.c.master_id == master_id
        )
    )

    # Видаляємо самого майстра
    await session.delete(master)

    await session.flush()

    return True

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

    # Видаляємо старі зв'язки
    await session.execute(
        delete(master_services).where(
            master_services.c.service_id == service_id
        )
    )

    # Додаємо нові зв'язки
    if master_ids:
        stmt = insert(master_services).values([
            {
                "service_id": service_id,
                "master_id": master_id
            }
            for master_id in master_ids
        ])

        await session.execute(stmt)

    await session.flush()

    return True