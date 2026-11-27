from datetime import time

from sqlalchemy.ext.asyncio import AsyncSession

from database.models import MasterSchedule

from database.repositories import (
    get_master_schedule,
    get_schedule_for_weekday,
    set_master_schedule
)

from services.master import get_master


# Отримати весь графік майстра
async def get_schedule(
    session: AsyncSession,
    master_id: int
) -> list[MasterSchedule]:

    # Перевіряємо існування майстра
    master = await get_master(
        session=session,
        master_id=master_id
    )

    if master is None:
        raise ValueError("Майстра не знайдено")

    return await get_master_schedule(
        session=session,
        master_id=master_id
    )


# Отримати графік на конкретний день
async def get_schedule_for_day(
    session: AsyncSession,
    master_id: int,
    weekday: int
) -> MasterSchedule | None:

    # Перевіряємо день тижня
    if not 0 <= weekday <= 6:
        raise ValueError(
            "weekday повинен бути в межах від 0 до 6"
        )

    # Перевіряємо існування майстра
    master = await get_master(
        session=session,
        master_id=master_id
    )

    if master is None:
        raise ValueError("Майстра не знайдено")

    return await get_schedule_for_weekday(
        session=session,
        master_id=master_id,
        weekday=weekday
    )


# Створити або оновити графік
async def update_schedule(
    session: AsyncSession,
    master_id: int,
    weekday: int,
    start_time: time | None = None,
    end_time: time | None = None,
    is_day_off: bool = False
) -> MasterSchedule:

    # Перевіряємо день тижня
    if not 0 <= weekday <= 6:
        raise ValueError(
            "weekday повинен бути в межах від 0 до 6"
        )

    # Перевіряємо існування майстра
    master = await get_master(
        session=session,
        master_id=master_id
    )

    if master is None:
        raise ValueError("Майстра не знайдено")

    # Якщо вихідний — час не має значення
    if is_day_off:
        start_time = time(0, 0)
        end_time = time(0, 0)

    else:
        # Перевіряємо наявність часу
        if start_time is None or end_time is None:
            raise ValueError(
                "Для робочого дня потрібно вказати "
                "початок і кінець роботи"
            )

        # Перевіряємо правильність часу
        if start_time >= end_time:
            raise ValueError(
                "Початок роботи повинен бути раніше за кінець"
            )

    return await set_master_schedule(
        session=session,
        master_id=master_id,
        weekday=weekday,
        start_time=start_time,
        end_time=end_time,
        is_day_off=is_day_off
    )
