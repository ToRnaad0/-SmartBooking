
import asyncio
import logging

from datetime import time

from database.engine import async_session, close_db
from services.master import get_masters
from services.master_schedule import update_schedule


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Графік майстрів
SCHEDULES = {
    "Андрій": [
        (time(9, 0), time(18, 0), False),   # Пн
        (time(9, 0), time(18, 0), False),   # Вт
        (None, None, True),                 # Ср
        (time(9, 0), time(18, 0), False),   # Чт
        (time(9, 0), time(18, 0), False),   # Пт
        (time(10, 0), time(16, 0), False),  # Сб
        (None, None, True),                 # Нд
    ],

    "Олена": [
        (time(9, 0), time(18, 0), False),   # Пн
        (time(9, 0), time(18, 0), False),   # Вт
        (time(9, 0), time(18, 0), False),   # Ср
        (None, None, True),                 # Чт
        (time(9, 0), time(18, 0), False),   # Пт
        (time(10, 0), time(16, 0), False),  # Сб
        (None, None, True),                 # Нд
    ],

    "Марія": [
        (None, None, True),                 # Пн
        (time(9, 0), time(18, 0), False),   # Вт
        (time(9, 0), time(18, 0), False),   # Ср
        (time(9, 0), time(18, 0), False),   # Чт
        (time(9, 0), time(18, 0), False),   # Пт
        (time(10, 0), time(16, 0), False),  # Сб
        (None, None, True),                 # Нд
    ]
}


WEEKDAYS = {
    0: "Понеділок",
    1: "Вівторок",
    2: "Середа",
    3: "Четвер",
    4: "П'ятниця",
    5: "Субота",
    6: "Неділя"
}


async def seed_schedule():

    try:
        async with async_session() as session:

            # Отримуємо майстрів із БД
            masters = await get_masters(session)

            masters_by_name = {
                master.name: master
                for master in masters
            }

            # Перевіряємо наявність усіх необхідних майстрів
            for master_name in SCHEDULES:
                if master_name not in masters_by_name:
                    raise ValueError(
                        f"Майстра '{master_name}' не знайдено в БД"
                    )

            # Заповнюємо графіки
            for master_name, schedule in SCHEDULES.items():

                master = masters_by_name[master_name]

                logger.info(
                    "Заповнення графіка майстра: %s",
                    master.name
                )

                for weekday, (start, end, is_day_off) in enumerate(schedule):

                    await update_schedule(
                        session=session,
                        master_id=master.id,
                        weekday=weekday,
                        start_time=start,
                        end_time=end,
                        is_day_off=is_day_off
                    )

                    logger.info(
                        "%s — %s: %s",
                        master.name,
                        WEEKDAYS[weekday],
                        "Вихідний" if is_day_off else f"{start:%H:%M}–{end:%H:%M}"
                    )

            # Один commit для всіх змін
            await session.commit()

            logger.info("Графіки всіх майстрів успішно збережено!")

    except Exception:
        logger.exception("Помилка під час створення графіків")

        # Відкат усіх змін
        # Якщо помилка виникла до commit, жоден графік не буде збережений
        try:
            await session.rollback()
        except Exception:
            pass

        raise


async def main():
    try:
        await seed_schedule()
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
