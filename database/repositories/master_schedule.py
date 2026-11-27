from datetime import time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import MasterSchedule


# Отримати весь графік майстра
async def get_master_schedule(
    session: AsyncSession,
    master_id: int
) -> list[MasterSchedule]:

    result = await session.execute(
        select(MasterSchedule)
        .where(MasterSchedule.master_id == master_id)
        .order_by(MasterSchedule.weekday)
    )

    return list(result.scalars().all())


# Отримати графік на конкретний день
async def get_schedule_for_weekday(
    session: AsyncSession,
    master_id: int,
    weekday: int
) -> MasterSchedule | None:

    if not 0 <= weekday <= 6:
        raise ValueError("weekday повинен бути в межах від 0 до 6")

    result = await session.execute(
        select(MasterSchedule).where(
            MasterSchedule.master_id == master_id,
            MasterSchedule.weekday == weekday
        )
    )

    return result.scalar_one_or_none()


# Створити або оновити графік
async def set_master_schedule(
    session: AsyncSession,
    master_id: int,
    weekday: int,
    start_time: time,
    end_time: time,
    is_day_off: bool = False
) -> MasterSchedule:

    if not 0 <= weekday <= 6:
        raise ValueError("weekday повинен бути в межах від 0 до 6")

    if not is_day_off and start_time >= end_time:
        raise ValueError("Початок роботи повинен бути раніше за кінець")

    schedule = await get_schedule_for_weekday(
        session=session,
        master_id=master_id,
        weekday=weekday
    )

    if schedule is None:
        schedule = MasterSchedule(
            master_id=master_id,
            weekday=weekday,
            start_time=start_time,
            end_time=end_time,
            is_day_off=is_day_off
        )

        session.add(schedule)

    else:
        schedule.start_time = start_time
        schedule.end_time = end_time
        schedule.is_day_off = is_day_off

    await session.flush()

    return schedule