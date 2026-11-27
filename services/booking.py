
from datetime import datetime, timezone, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Booking, User, Service, Master

from database.repositories import (
    create_booking,
    get_booking_by_id,
    get_user_bookings as repo_get_user_bookings,
    get_user_by_id,
    cancel_booking,
    get_all_bookings,
    get_all_bookings_with_details
)

from services.master import (
    get_master,
    get_masters_for_service
)

from services.service import get_service



# Отримати бронювання за ID
async def get_booking(
    session: AsyncSession,
    booking_id: int
) -> Booking | None:

    return await get_booking_by_id(
        session=session,
        booking_id=booking_id
    )


# Отримати бронювання користувача
async def get_user_bookings(
    session: AsyncSession,
    user_id: int
) -> list[Booking]:

    return await repo_get_user_bookings(
        session=session,
        user_id=user_id
    )


# Створити бронювання
async def add_booking(
    session: AsyncSession,
    user_id: int,
    master_id: int,
    service_id: int,
    start_at: datetime,
    end_at: datetime
) -> Booking:

    # 1. Перевіряємо існування користувача
    user = await get_user_by_id(
        session=session,
        user_id=user_id
    )

    if user is None:
        raise ValueError("Користувача не знайдено")

    # 2. Перевіряємо існування та активність майстра
    master = await get_master(
        session=session,
        master_id=master_id
    )

    if master is None or not master.is_active:
        raise ValueError("Майстра не знайдено або він неактивний")

    # 3. Перевіряємо існування та активність послуги
    service = await get_service(
        session=session,
        service_id=service_id
    )

    if service is None or not service.is_active:
        raise ValueError("Послугу не знайдено або вона неактивна")

    # 4. Перевіряємо, чи майстер надає цю послугу
    masters = await get_masters_for_service(
        session=session,
        service_id=service_id
    )

    if not any(item.id == master_id for item in masters):
        raise ValueError("Майстер не надає цю послугу")

    # 5. Перевіряємо часові пояси
    if start_at.tzinfo is None or start_at.utcoffset() is None:
        raise ValueError("start_at повинен містити часовий пояс")

    if end_at.tzinfo is None or end_at.utcoffset() is None:
        raise ValueError("end_at повинен містити часовий пояс")

    # 6. Перевіряємо правильність часу
    if end_at <= start_at:
        raise ValueError("Кінець бронювання повинен бути пізніше початку")

    if end_at - start_at != timedelta(minutes=service.duration_minutes):
        raise ValueError("Тривалість бронювання не відповідає послузі")

    # 7. Забороняємо бронювання в минулому
    if start_at < datetime.now(timezone.utc):
        raise ValueError("Не можна створити бронювання в минулому")

    # 8. Створюємо бронювання через Repository
    return await create_booking(
        session=session,
        user_id=user_id,
        master_id=master_id,
        service_id=service_id,
        master_name=master.name,
        service_name=service.name,
        service_price=service.price,
        start_at=start_at,
        end_at=end_at
    )

async def get_upcoming_user_bookings(
    session: AsyncSession,
    user_id: int
) -> list[Booking]:

    return await get_user_bookings(
        session=session,
        user_id=user_id
    )

# Скасувати бронювання користувача
async def cancel_user_booking(
    session: AsyncSession,
    booking_id: int,
    user_id: int
) -> Booking:

    # 1. Перевіряємо існування бронювання
    booking = await get_booking_by_id(
        session=session,
        booking_id=booking_id
    )

    if booking is None:
        raise ValueError("Бронювання не знайдено.")

    # 2. Перевіряємо власника
    if booking.user_id != user_id:
        raise ValueError("Це бронювання не належить вам.")

    # 3. Перевіряємо статус
    if booking.status != "confirmed":
        raise ValueError("Можна скасувати лише підтверджене бронювання.")

    # 4. Перевіряємо час початку
    now = datetime.now(timezone.utc)

    if booking.start_at <= now:
        raise ValueError("Не можна скасувати бронювання, яке вже почалося.")

    # 5. Скасовуємо бронювання
    cancelled_booking = await cancel_booking(
        session=session,
        booking_id=booking_id
    )

    return cancelled_booking

# Отримати всі активні бронювання
async def get_all_active_bookings(
    session: AsyncSession,
    start_at: datetime | None = None,
    end_at: datetime | None = None
) -> list[Booking]:

    return await get_all_bookings(
        session=session,
        start_at=start_at,
        end_at=end_at
    )


async def get_bookings_with_details(
    session: AsyncSession
) -> list[tuple[Booking, User, Service, Master]]:

    return await get_all_bookings_with_details(
        session=session
    )


# Адміністративне скасування бронювання

async def cancel_admin_booking(
    session: AsyncSession,
    booking_id: int
) -> tuple[Booking, User, Service, Master]:

    if type(booking_id) is not int or booking_id <= 0:
        raise ValueError("Некоректний ID бронювання")

    booking = await get_booking_by_id(
        session=session,
        booking_id=booking_id
    )

    if booking is None:
        raise ValueError("Бронювання не знайдено")

    if booking.status != "confirmed":
        raise ValueError("Це бронювання вже не є активним")

    user = await get_user_by_id(
        session=session,
        user_id=booking.user_id
    )

    service = await get_service(
        session=session,
        service_id=booking.service_id
    )

    master = await get_master(
        session=session,
        master_id=booking.master_id
    )

    if user is None or service is None or master is None:
        raise ValueError("Не вдалося отримати дані бронювання")

    cancelled_booking = await cancel_booking(
        session=session,
        booking_id=booking_id
    )

    if cancelled_booking is None:
        raise ValueError("Не вдалося скасувати бронювання")

    return cancelled_booking, user, service, master
