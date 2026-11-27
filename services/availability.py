
from datetime import date, datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Booking
from database.repositories import get_master_bookings

from services.master import get_master, get_masters_for_service
from services.service import get_service
from services.master_schedule import get_schedule_for_day


KYIV_TZ = ZoneInfo("Europe/Kyiv")

SLOT_STEP = timedelta(minutes=30)


# Отримати доступні часові слоти
async def get_available_slots(
    session: AsyncSession,
    master_id: int,
    service_id: int,
    target_date: date
) -> list[datetime]:

    # 1. Перевіряємо майстра
    master = await get_master(
        session=session,
        master_id=master_id
    )

    if master is None or not master.is_active:
        raise ValueError("Майстра не знайдено або він неактивний")

    # 2. Перевіряємо послугу
    service = await get_service(
        session=session,
        service_id=service_id
    )

    if service is None or not service.is_active:
        raise ValueError("Послугу не знайдено або вона неактивна")

    # 3. Перевіряємо, чи майстер надає послугу
    masters = await get_masters_for_service(
        session=session,
        service_id=service_id
    )

    if not any(item.id == master_id for item in masters):
        raise ValueError("Майстер не надає цю послугу")

    # 4. Отримуємо графік майстра
    weekday = target_date.weekday()

    schedule = await get_schedule_for_day(
        session=session,
        master_id=master_id,
        weekday=weekday
    )

    if schedule is None or schedule.is_day_off:
        return []

    # 5. Отримуємо тривалість послуги
    duration = timedelta(minutes=service.duration_minutes)

    # 6. Формуємо межі робочого дня
    work_start = datetime.combine(
        target_date,
        schedule.start_time,
        tzinfo=KYIV_TZ
    )

    work_end = datetime.combine(
        target_date,
        schedule.end_time,
        tzinfo=KYIV_TZ
    )

    # 7. Формуємо межі потрібного дня
    day_start = datetime.combine(
        target_date,
        time.min,
        tzinfo=KYIV_TZ
    )

    day_end = datetime.combine(
        target_date + timedelta(days=1),
        time.min,
        tzinfo=KYIV_TZ
    )

    # 8. Отримуємо бронювання майстра
    bookings = await get_master_bookings(
        session=session,
        master_id=master_id,
        start_at=day_start,
        end_at=day_end
    )

    # 9. Поточний час
    now = datetime.now(KYIV_TZ)

    available_slots = []

    # 10. Генеруємо можливі слоти
    slot_start = work_start

    while slot_start + duration <= work_end:

        slot_end = slot_start + duration

        # Не дозволяємо бронювання в минулому
        if slot_start <= now:
            slot_start += SLOT_STEP
            continue

        # Перевіряємо перетин з іншими бронюваннями
        has_conflict = any(
            slot_start < booking.end_at
            and slot_end > booking.start_at
            for booking in bookings
        )

        if not has_conflict:
            available_slots.append(slot_start)

        slot_start += SLOT_STEP

    return available_slots
