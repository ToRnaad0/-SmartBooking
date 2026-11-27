
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import asyncio

from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select, insert

from database.engine import async_session, close_db

from database.models.user import User
from database.models.service import Service
from database.models.master import Master
from database.models.master_schedule import MasterSchedule
from database.models.booking import Booking
from database.models.master_service import master_services


KYIV = ZoneInfo("Europe/Kyiv")


# =========================================================
# DEMO USERS
# =========================================================

DEMO_USERS = [
    {
        "telegram_id": 900001001,
        "username": "demo_anna",
        "first_name": "Анна",
        "last_name": "Клієнт",
    },
    {
        "telegram_id": 900001002,
        "username": "demo_maria",
        "first_name": "Марія",
        "last_name": "Клієнт",
    },
    {
        "telegram_id": 900001003,
        "username": "demo_oleh",
        "first_name": "Олег",
        "last_name": "Клієнт",
    },
    {
        "telegram_id": 900001004,
        "username": "demo_ira",
        "first_name": "Ірина",
        "last_name": "Клієнт",
    },
    {
        "telegram_id": 900001005,
        "username": "demo_max",
        "first_name": "Максим",
        "last_name": "Клієнт",
    },
]


# =========================================================
# DEMO SERVICES
# =========================================================

DEMO_SERVICES = [
    {
        "name": "Жіноча стрижка",
        "description": "Стрижка з урахуванням форми обличчя, структури волосся та побажань клієнта.",
        "price": 600,
        "duration_minutes": 60,
    },
    {
        "name": "Чоловіча стрижка",
        "description": "Класична або сучасна чоловіча стрижка.",
        "price": 400,
        "duration_minutes": 45,
    },
    {
        "name": "Стрижка + укладка",
        "description": "Стрижка та професійна укладка волосся.",
        "price": 850,
        "duration_minutes": 90,
    },
    {
        "name": "Фарбування волосся",
        "description": "Професійне фарбування з індивідуальним підбором відтінку.",
        "price": 1800,
        "duration_minutes": 180,
    },
    {
        "name": "Тонування волосся",
        "description": "Оновлення кольору та надання волоссю бажаного відтінку.",
        "price": 1200,
        "duration_minutes": 120,
    },
    {
        "name": "Укладка",
        "description": "Професійна укладка для повсякденного образу або особливої події.",
        "price": 700,
        "duration_minutes": 60,
    },
    {
        "name": "Манікюр без покриття",
        "description": "Гігієнічний манікюр та догляд за нігтями.",
        "price": 550,
        "duration_minutes": 60,
    },
    {
        "name": "Манікюр з гель-лаком",
        "description": "Манікюр з нанесенням гель-лаку та оформленням нігтів.",
        "price": 900,
        "duration_minutes": 120,
    },
    {
        "name": "Педикюр",
        "description": "Догляд за стопами та нігтями, гігієнічний педикюр.",
        "price": 850,
        "duration_minutes": 90,
    },
    {
        "name": "Корекція та фарбування брів",
        "description": "Корекція форми брів та фарбування для виразного результату.",
        "price": 400,
        "duration_minutes": 45,
    },
]


# =========================================================
# DEMO MASTERS
# =========================================================

DEMO_MASTERS = [
    {
        "name": "Анна Коваль",
        "description": "Перукар-колорист. Спеціалізується на жіночих стрижках, фарбуванні та створенні стильних образів.",
        "phone": None,
    },
    {
        "name": "Марія Бондар",
        "description": "Майстер манікюру та педикюру. Уважна до деталей і якості роботи.",
        "phone": None,
    },
    {
        "name": "Софія Мельник",
        "description": "Майстер нігтьового сервісу та оформлення брів.",
        "phone": None,
    },
    {
        "name": "Ірина Шевченко",
        "description": "Перукар-стиліст. Виконує жіночі та чоловічі стрижки й укладки.",
        "phone": None,
    },
]


# =========================================================
# MASTER - SERVICE RELATIONS
# =========================================================

MASTER_SERVICE_NAMES = {
    "Анна Коваль": [
        "Жіноча стрижка",
        "Стрижка + укладка",
        "Фарбування волосся",
        "Тонування волосся",
        "Укладка",
    ],
    "Марія Бондар": [
        "Манікюр без покриття",
        "Манікюр з гель-лаком",
        "Педикюр",
    ],
    "Софія Мельник": [
        "Манікюр без покриття",
        "Манікюр з гель-лаком",
        "Педикюр",
        "Корекція та фарбування брів",
    ],
    "Ірина Шевченко": [
        "Жіноча стрижка",
        "Чоловіча стрижка",
        "Стрижка + укладка",
        "Укладка",
    ],
}


# =========================================================
# MASTER SCHEDULES
# weekday: 0 = Monday, 6 = Sunday
# None = day off
# =========================================================

MASTER_WORKING_HOURS = {
    "Анна Коваль": {
        0: ("09:00", "18:00"),
        1: ("09:00", "18:00"),
        2: ("10:00", "19:00"),
        3: ("09:00", "18:00"),
        4: ("09:00", "19:00"),
        5: ("10:00", "17:00"),
        6: None,
    },
    "Марія Бондар": {
        0: None,
        1: ("09:00", "19:00"),
        2: ("09:00", "19:00"),
        3: None,
        4: ("09:00", "19:00"),
        5: ("10:00", "17:00"),
        6: None,
    },
    "Софія Мельник": {
        0: ("10:00", "19:00"),
        1: ("10:00", "19:00"),
        2: None,
        3: ("10:00", "19:00"),
        4: ("09:00", "17:00"),
        5: ("10:00", "16:00"),
        6: None,
    },
    "Ірина Шевченко": {
        0: ("09:00", "17:00"),
        1: None,
        2: ("09:00", "18:00"),
        3: ("09:00", "18:00"),
        4: ("10:00", "19:00"),
        5: None,
        6: None,
    },
}


# =========================================================
# DEMO BOOKINGS
# =========================================================

DEMO_BOOKINGS = [
    {
        "user": 900001001,
        "master": "Анна Коваль",
        "service": "Жіноча стрижка",
        "status": "completed",
        "period": "past",
    },
    {
        "user": 900001002,
        "master": "Марія Бондар",
        "service": "Манікюр без покриття",
        "status": "completed",
        "period": "past",
    },
    {
        "user": 900001003,
        "master": "Ірина Шевченко",
        "service": "Чоловіча стрижка",
        "status": "completed",
        "period": "past",
    },
    {
        "user": 900001004,
        "master": "Софія Мельник",
        "service": "Корекція та фарбування брів",
        "status": "cancelled",
        "period": "past",
    },
    {
        "user": 900001005,
        "master": "Марія Бондар",
        "service": "Педикюр",
        "status": "cancelled",
        "period": "past",
    },
    {
        "user": 900001001,
        "master": "Анна Коваль",
        "service": "Фарбування волосся",
        "status": "confirmed",
        "period": "future",
    },
    {
        "user": 900001002,
        "master": "Софія Мельник",
        "service": "Манікюр з гель-лаком",
        "status": "confirmed",
        "period": "future",
    },
    {
        "user": 900001003,
        "master": "Ірина Шевченко",
        "service": "Укладка",
        "status": "confirmed",
        "period": "future",
    },
]


# =========================================================
# USERS
# =========================================================

async def seed_users(session):
    result = await session.scalars(select(User))
    existing_ids = {
        user.telegram_id
        for user in result.all()
    }

    added = 0

    for data in DEMO_USERS:
        if data["telegram_id"] in existing_ids:
            continue

        session.add(User(**data))
        existing_ids.add(data["telegram_id"])
        added += 1

    await session.flush()

    print(f"Users: added {added}")


# =========================================================
# SERVICES
# =========================================================

async def seed_services(session):
    result = await session.scalars(select(Service))
    existing_names = {
        service.name
        for service in result.all()
    }

    added = 0

    for data in DEMO_SERVICES:
        if data["name"] in existing_names:
            continue

        session.add(Service(**data))
        existing_names.add(data["name"])
        added += 1

    await session.flush()

    print(f"Services: added {added}")


# =========================================================
# MASTERS
# =========================================================

async def seed_masters(session):
    result = await session.scalars(select(Master))
    existing_names = {
        master.name
        for master in result.all()
    }

    added = 0

    for data in DEMO_MASTERS:
        if data["name"] in existing_names:
            continue

        session.add(Master(**data))
        existing_names.add(data["name"])
        added += 1

    await session.flush()

    print(f"Masters: added {added}")


# =========================================================
# MASTER - SERVICE RELATIONS
# =========================================================

async def seed_master_services(session):
    masters_result = await session.scalars(select(Master))
    masters = {
        master.name: master.id
        for master in masters_result.all()
    }

    services_result = await session.scalars(select(Service))
    services = {
        service.name: service.id
        for service in services_result.all()
    }

    existing_result = await session.execute(
        select(
            master_services.c.master_id,
            master_services.c.service_id,
        )
    )
    existing_links = set(existing_result.all())

    new_links = []

    for master_name, service_names in MASTER_SERVICE_NAMES.items():
        master_id = masters.get(master_name)

        if master_id is None:
            raise ValueError(f"Майстра не знайдено: {master_name}")

        for service_name in service_names:
            service_id = services.get(service_name)

            if service_id is None:
                raise ValueError(f"Послугу не знайдено: {service_name}")

            link = (master_id, service_id)

            if link not in existing_links:
                new_links.append({
                    "master_id": master_id,
                    "service_id": service_id,
                })
                existing_links.add(link)

    if new_links:
        await session.execute(insert(master_services), new_links)

    print(f"Master-service links: added {len(new_links)}")


# =========================================================
# MASTER SCHEDULES
# =========================================================

async def seed_schedules(session):
    result = await session.scalars(select(Master))
    masters = {
        master.name: master.id
        for master in result.all()
    }

    result = await session.scalars(select(MasterSchedule))
    existing_schedules = {
        (schedule.master_id, schedule.weekday): schedule
        for schedule in result.all()
    }

    added = 0
    updated = 0

    for master_name, weekly_schedule in MASTER_WORKING_HOURS.items():
        master_id = masters.get(master_name)

        if master_id is None:
            raise ValueError(f"Майстра не знайдено: {master_name}")

        for weekday, hours in weekly_schedule.items():
            if hours is None:
                start_time = time(0, 0)
                end_time = time(0, 0)
                is_day_off = True
            else:
                start_time = time.fromisoformat(hours[0])
                end_time = time.fromisoformat(hours[1])
                is_day_off = False

            key = (master_id, weekday)
            schedule = existing_schedules.get(key)

            if schedule is None:
                schedule = MasterSchedule(
                    master_id=master_id,
                    weekday=weekday,
                    start_time=start_time,
                    end_time=end_time,
                    is_day_off=is_day_off,
                )
                session.add(schedule)
                existing_schedules[key] = schedule
                added += 1
            else:
                schedule.start_time = start_time
                schedule.end_time = end_time
                schedule.is_day_off = is_day_off
                updated += 1

    await session.flush()

    print(f"Schedules: added {added}, updated {updated}")


# =========================================================
# BOOKING SLOT GENERATION
# =========================================================

def find_booking_slot(
    master_id: int,
    duration_minutes: int,
    period: str,
    schedules: dict,
    existing_bookings: list,
):
    today = datetime.now(KYIV).date()

    if period == "past":
        date_offsets = range(1, 29)
    else:
        date_offsets = range(1, 29)

    for offset in date_offsets:
        if period == "past":
            target_date = today - timedelta(days=offset)
        else:
            target_date = today + timedelta(days=offset)

        schedule = schedules.get((master_id, target_date.weekday()))

        if schedule is None or schedule.is_day_off:
            continue

        start_minutes = (
            schedule.start_time.hour * 60
            + schedule.start_time.minute
        )
        end_minutes = (
            schedule.end_time.hour * 60
            + schedule.end_time.minute
        )

        for minute in range(start_minutes, end_minutes, 30):
            start_at = datetime.combine(
                target_date,
                time(minute // 60, minute % 60),
                tzinfo=KYIV,
            )

            end_at = start_at + timedelta(
                minutes=duration_minutes
            )

            if end_at.time().replace(tzinfo=None) > schedule.end_time:
                continue

            conflict = False

            for booking in existing_bookings:
                if booking.master_id != master_id:
                    continue

                if booking.status == "cancelled":
                    continue

                if (
                    start_at < booking.end_at
                    and end_at > booking.start_at
                ):
                    conflict = True
                    break

            if not conflict:
                return start_at, end_at

    return None


# =========================================================
# BOOKINGS
# =========================================================

async def seed_bookings(session):
    users_result = await session.scalars(select(User))
    users = {
        user.telegram_id: user
        for user in users_result.all()
    }

    masters_result = await session.scalars(select(Master))
    masters = {
        master.name: master
        for master in masters_result.all()
    }

    services_result = await session.scalars(select(Service))
    services = {
        service.name: service
        for service in services_result.all()
    }

    schedules_result = await session.scalars(select(MasterSchedule))
    schedules = {
        (schedule.master_id, schedule.weekday): schedule
        for schedule in schedules_result.all()
    }

    bookings_result = await session.scalars(select(Booking))
    existing_bookings = list(bookings_result.all())

    existing_signatures = {
        (
            booking.user_id,
            booking.master_id,
            booking.service_id,
            booking.status,
        )
        for booking in existing_bookings
        if booking.user_id is not None
        and booking.master_id is not None
        and booking.service_id is not None
    }

    added = 0

    for data in DEMO_BOOKINGS:
        user = users.get(data["user"])
        master = masters.get(data["master"])
        service = services.get(data["service"])

        if user is None:
            raise ValueError(f"Клієнта не знайдено: {data['user']}")

        if master is None:
            raise ValueError(f"Майстра не знайдено: {data['master']}")

        if service is None:
            raise ValueError(f"Послугу не знайдено: {data['service']}")

        if service.name not in MASTER_SERVICE_NAMES.get(master.name, []):
            raise ValueError(
                f"{master.name} не виконує послугу {service.name}"
            )

        signature = (
            user.id,
            master.id,
            service.id,
            data["status"],
        )

        if signature in existing_signatures:
            continue

        slot = find_booking_slot(
            master_id=master.id,
            duration_minutes=service.duration_minutes,
            period=data["period"],
            schedules=schedules,
            existing_bookings=existing_bookings,
        )

        if slot is None:
            print(
                f"WARNING: no free slot for "
                f"{master.name} / {service.name}"
            )
            continue

        start_at, end_at = slot

        booking = Booking(
            user_id=user.id,
            master_id=master.id,
            service_id=service.id,
            master_name=master.name,
            service_name=service.name,
            service_price=service.price,
            start_at=start_at,
            end_at=end_at,
            status=data["status"],
        )

        session.add(booking)
        await session.flush()

        existing_bookings.append(booking)
        existing_signatures.add(signature)
        added += 1

    print(f"Bookings: added {added}")


# =========================================================
# MAIN
# =========================================================

async def main():
    try:
        async with async_session() as session:
            async with session.begin():
                print("\nStarting database seeding...\n")

                await seed_users(session)
                await seed_services(session)
                await seed_masters(session)
                await seed_master_services(session)
                await seed_schedules(session)
                await seed_bookings(session)

        print("\nSeed completed successfully!")

    except Exception as error:
        print(f"\nSeed failed: {error}")
        raise

    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
