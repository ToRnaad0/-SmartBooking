
from sqlalchemy import select, insert
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import master_services


async def assign_service_to_master(
    session: AsyncSession,
    master_id: int,
    service_id: int
) -> None:

    # Перевіряємо, чи існує такий зв'язок
    stmt = select(master_services).where(
        master_services.c.master_id == master_id,
        master_services.c.service_id == service_id
    )

    result = await session.execute(stmt)

    # Якщо зв'язку немає — створюємо його
    if result.first() is None:

        stmt = insert(master_services).values(
            master_id=master_id,
            service_id=service_id
        )

        await session.execute(stmt)
