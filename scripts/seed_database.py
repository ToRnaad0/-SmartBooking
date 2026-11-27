
# scripts/seed_database.py

import asyncio
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload

from database.engine import async_session
from database.models import (
    User,
    Service,
    Master,
    MasterSchedule,
    Booking,
)


TZ = ZoneInfo("Europe/Kyiv")


# --------------------------------------------------
# Демонстраційні послуги
# --------------------------------------------------

SERVICES_DATA = [
    {
        "name": "Класичний манікюр",
        "description": "Обробка нігтів та догляд за кутикулою",
        "price": Decimal("500.00"),
        "duration": 60,
    },
    {
        "name": "Манікюр з гель-лаком",
        "description": "Манікюр, покриття гель-лаком та вирівнювання",
        "price": Decimal("850.00"),
        "duration": 120,
    },
    {
        "name": "Педикюр",
        "description": "Комплексний догляд за стопами та нігтями",
        "price": Decimal("700.00"),
        "duration": 90,
    },
    {
        "name": "Жіноча стрижка",
        "description": "Стрижка з урахуванням побажань клієнта",
        "price": Decimal("600.00"),
        "duration": 60,
    },
    {
        "name": "Фарбування волосся",
        "description": "Професійне фарбування волосся",
        "price": Decimal("1800.00"),
        "duration": 180,
    },
    {
        "name": "Укладання волосся",
        "description": "Щоденне або святкове укладання",
        "price": Decimal("700.00"),
        "duration": 60,
    },
    {
        "name": "Корекція брів",
        "description": "Моделювання форми та корекція брів",
        "price": Decimal("350.00"),
        "duration": 30,
    },
    {
        "name": "Фарбування брів",
        "description": "Корекція форми та фарбування брів",
        "price": Decimal("450.00"),
        "duration": 45,
    },
]


# --------------------------------------------------
# Демонстраційні майстри та їхні послуги
# --------------------------------------------------

MASTERS_DATA = [
    {
        "name": "Анна Коваль",
        "description": "Майстриня манікюру. Спеціалізується на класичному манікюрі та покритті гель-лаком.",
        "phone": "+380000000001",
        "services": [
            "Класичний манікюр",
            "Манікюр з гель-лаком",
        ],
        "work_start": time(9, 0),
        "work_end": time(18, 0),
        "day_off": 6,
    },
    {
        "name": "Марія Бондар",
        "description": "Майстриня педикюру та манікюру. Уважна до деталей і комфорту клієнтів.",
        "phone": "+380000000002",
        "services": [
            "Педикюр",
            "Класичний манікюр",
        ],
        "work_start": time(10, 0),
        "work_end": time(19, 0),
        "day_off": 2,
    },
    {
        "name": "Олена Шевченко",
        "description": "Перукарка-колористка. Жіночі стрижки, фарбування та укладання.",
        "phone": "+380000000003",
        "services": [
            "Жіноча стрижка",
            "Фарбування волосся",
            "Укладання волосся",
        ],
        "work_start": time(9, 0),
        "work_end": time(17, 0),
        "day_off": 0,
    },
    {
        "name": "Ірина Мельник",
        "description": "Майстриня оформлення брів. Допомагає підібрати форму та відтінок.",
        "phone": "+380000000004",
        "services": [
            "Корекція брів",
            "Фарбування брів",
        ],
        "work_start": time(10, 0),
        "work_end": time(18, 0),
        "day_off": 5,
    },
]


# --------------------------------------------------
# Демонстраційні клієнти
# --------------------------------------------------

CLIENTS_DATA = [
    {
        "telegram_id": 900000001,
        "first_name": "Олександр",
        "last_name": "Тестовий",
        "username": "demo_client_1",
    },
    {
        "telegram_id": 900000002,
        "first_name": "Марія",
        "last_name": "Тестова",
        "username": "demo_client_2",
    },
    {
        "telegram_id": 900000003,
        "first_name": "Андрій",
        "last_name": "Демонстраційний",
        "username": "demo_client_3",
    },
    {
        "telegram_id": 900000004,
        "first_name": "Софія",
        "last_name": "Демонстраційна",
        "username": "demo_client_4",
    },
    {
        "telegram_id": 900000005,
        "first_name": "Дмитро",
        "last_name": "Тестовий",
        "username": "demo_client_5",
    },
]


# --------------------------------------------------
# Допоміжні функції
# --------------------------------------------------

def get_next_weekday(weekday: int) -> date:
    """Повертає найближчу майбутню дату потрібного дня тижня."""

    today = datetime.now(TZ).date()

    days_ahead = (weekday - today.weekday()) % 7

    if days_ahead == 0:
        days_ahead = 7

    return today + timedelta(days=days_ahead)


async def get_or_create_service(session, data: dict) -> Service:
    result = await session.execute(
        select(Service).where(Service.name == data["name"])
    )

    service = result.scalar_one_or_none()

    if service is None:
        service = Service(
            name=data["name"],
            description=data["description"],
            price=data["price"],
            duration_minutes=data["duration"],
            is_active=True,
        )
        session.add(service)
    else:
        service.description = data["description"]
        service.price = data["price"]
        service.duration_minutes = data["duration"]
        service.is_active = True

    return service


async def get_or_create_master(session, data: dict) -> Master:
    result = await session.execute(
        select(Master)
        .options(selectinload(Master.services))
        .where(Master.name == data["name"])
    )

    master = result.scalar_one_or_none()

    if master is None:
        master = Master(
            name=data["name"],
            description=data["description"],
            phone=data["phone"],
            is_active=True,
        )
        session.add(master)
    else:
        master.description = data["description"]
        master.phone = data["phone"]
        master.is_active = True

    return master


async def get_or_create_client(session, data: dict) -> User:
    result = await session.execute(
        select(User).where(
            User.telegram_id == data["telegram_id"]
        )
    )

    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            telegram_id=data["telegram_id"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            username=data["username"],
        )
        session.add(user)
    else:
        user.first_name = data["first_name"]
        user.last_name = data["last_name"]
        user.username = data["username"]

    return user


# --------------------------------------------------
# Графіки роботи
# --------------------------------------------------

async def seed_schedules(session, masters: dict):
    for master_name, master in masters.items():
        data = next(
            item for item in MASTERS_DATA
            if item["name"] == master_name
        )

        for weekday in range(7):
            result = await session.execute(
                select(MasterSchedule).where(
                    MasterSchedule.master_id == master.id,
                    MasterSchedule.weekday == weekday,
                )
            )

            schedule = result.scalar_one_or_none()

            is_day_off = weekday == data["day_off"]

            if schedule is None:
                schedule = MasterSchedule(
                    master_id=master.id,
                    weekday=weekday,
                    start_time=data["work_start"],
                    end_time=data["work_end"],
                    is_day_off=is_day_off,
                )
                session.add(schedule)
            else:
                schedule.start_time = data["work_start"]
                schedule.end_time = data["work_end"]
                schedule.is_day_off = is_day_off


# --------------------------------------------------
# Демонстраційні записи
# --------------------------------------------------

async def seed_bookings(session, masters, services, clients):
    # Видаляємо лише попередні бронювання наших demo-клієнтів.
    # Реальні записи інших користувачів не зачіпаємо.
    demo_user_ids = [client.id for client in clients]

    await session.execute(
        delete(Booking).where(
            Booking.user_id.in_(demo_user_ids)
        )
    )

    bookings_data = [
        # Майстер, послуга, клієнт, день тижня, час
        ("Анна Коваль", "Класичний манікюр", 0, 1, time(10, 0)),
        ("Анна Коваль", "Манікюр з гель-лаком", 1, 3, time(13, 0)),

        ("Марія Бондар", "Педикюр", 2, 0, time(11, 0)),
        ("Марія Бондар", "Класичний манікюр", 3, 4, time(14, 0)),

        ("Олена Шевченко", "Жіноча стрижка", 4, 1, time(10, 0)),
        ("Олена Шевченко", "Фарбування волосся", 0, 4, time(13, 0)),

        ("Ірина Мельник", "Корекція брів", 1, 2, time(11, 0)),
        ("Ірина Мельник", "Фарбування брів", 2, 3, time(14, 0)),
    ]

    for master_name, service_name, client_index, weekday, start_time in bookings_data:
        master = masters[master_name]
        service = services[service_name]
        client = clients[client_index]

        booking_date = get_next_weekday(weekday)

        start_at = datetime.combine(
            booking_date,
            start_time,
        ).replace(tzinfo=TZ)

        end_at = start_at + timedelta(
            minutes=service.duration_minutes
        )

        booking = Booking(
            user_id=client.id,
            master_id=master.id,
            service_id=service.id,
            start_at=start_at,
            end_at=end_at,
            status="confirmed",
        )

        session.add(booking)


# --------------------------------------------------
# Основна функція
# --------------------------------------------------

async def seed_database():
    async with async_session() as session:
        try:
            # 1. Створюємо послуги
            services = {}

            for data in SERVICES_DATA:
                service = await get_or_create_service(session, data)
                services[service.name] = service

            await session.flush()

            # 2. Створюємо майстрів
            masters = {}

            for data in MASTERS_DATA:
                master = await get_or_create_master(session, data)
                masters[master.name] = master

            await session.flush()

            # 3. Прив'язуємо послуги до майстрів
            for data in MASTERS_DATA:
                master = masters[data["name"]]

                # Для кожного майстра отримуємо його послуги окремим запитом
                result = await session.execute(
                    select(Master)
                    .options(selectinload(Master.services))
                    .where(Master.id == master.id)
                )

                master = result.scalar_one()

                for service_name in data["services"]:
                    service = services[service_name]

                    if all(existing.id != service.id for existing in master.services):
                        master.services.append(service)

            # 4. Створюємо графіки
            await seed_schedules(session, masters)

            # 5. Створюємо клієнтів
            clients = []

            for data in CLIENTS_DATA:
                client = await get_or_create_client(session, data)
                clients.append(client)

            await session.flush()

            # 6. Створюємо демонстраційні записи
            await seed_bookings(
                session,
                masters,
                services,
                clients,
            )

            await session.commit()

            print("\nБазу успішно заповнено!")
            print(f"Послуг: {len(services)}")
            print(f"Майстрів: {len(masters)}")
            print(f"Клієнтів: {len(clients)}")
            print("Графіки: створено для всіх майстрів")
            print("Демонстраційних записів: 8")

        except Exception:
            await session.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(seed_database())
