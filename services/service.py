
from decimal import Decimal, InvalidOperation

from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Service

from database.repositories.service import (
    get_active_services,
    get_service_by_id,
    create_service,
    get_all_services as get_all_services_repository,
    update_service as update_service_repository,
    has_bookings_for_service,
    delete_service as delete_service_repository,
    update_service_masters,
)

from database.repositories.master import get_active_masters


# Спільна валідація даних послуги
def _validate_service_data(
    name: str,
    description: str | None,
    price: Decimal,
    duration_minutes: int
) -> tuple[str, str | None, Decimal, int]:

    if not isinstance(name, str):
        raise ValueError("Назва повинна бути текстом")

    name = name.strip()

    if not name:
        raise ValueError("Назва послуги не може бути порожньою")

    if len(name) > 128:
        raise ValueError(
            "Назва послуги не може перевищувати 128 символів"
        )

    if description is not None:
        if not isinstance(description, str):
            raise ValueError("Опис повинен бути текстом")

        description = description.strip() or None

    try:
        price = Decimal(str(price))
    except (InvalidOperation, ValueError):
        raise ValueError("Некоректна ціна")

    if not price.is_finite() or price <= 0:
        raise ValueError("Ціна повинна бути більшою за 0")

    price = price.normalize()

    if price.as_tuple().exponent < -2:
        raise ValueError(
            "Ціна повинна містити не більше 2 знаків після коми"
        )

    if not isinstance(duration_minutes, int) or isinstance(duration_minutes, bool):
        raise ValueError("Тривалість повинна бути цілим числом")

    if duration_minutes <= 0:
        raise ValueError("Тривалість повинна бути більшою за 0")

    return name, description, price, duration_minutes


# A. Отримати каталог активних послуг
async def get_catalog(
    session: AsyncSession
) -> list[Service]:

    return await get_active_services(session)


# B. Отримати послугу за ID
async def get_service(
    session: AsyncSession,
    service_id: int
) -> Service | None:

    return await get_service_by_id(session, service_id)


# C. Отримати всі послуги
async def get_all_services(
    session: AsyncSession
) -> list[Service]:

    return await get_all_services_repository(
        session=session
    )


# D. Створити послугу
async def add_service(
    session: AsyncSession,
    name: str,
    description: str | None,
    price: Decimal,
    duration_minutes: int
) -> Service:

    name, description, price, duration_minutes = (
        _validate_service_data(
            name=name,
            description=description,
            price=price,
            duration_minutes=duration_minutes
        )
    )

    return await create_service(
        session=session,
        name=name,
        description=description,
        price=price,
        duration_minutes=duration_minutes
    )


# E. Редагувати послугу
async def edit_service(
    session: AsyncSession,
    service_id: int,
    name: str,
    description: str | None,
    price: Decimal,
    duration_minutes: int
) -> Service:

    name, description, price, duration_minutes = (
        _validate_service_data(
            name=name,
            description=description,
            price=price,
            duration_minutes=duration_minutes
        )
    )

    service = await update_service_repository(
        session=session,
        service_id=service_id,
        name=name,
        description=description,
        price=price,
        duration_minutes=duration_minutes
    )

    if service is None:
        raise ValueError("Послугу не знайдено")

    return service


async def remove_service(
    session: AsyncSession,
    service_id: int
) -> Service:
    if type(service_id) is not int or service_id <= 0:
        raise ValueError("ID послуги має бути додатним цілим числом")

    service = await get_service(
        session=session,
        service_id=service_id
    )

    if service is None:
        raise ValueError("Послугу не знайдено")

    has_bookings = await has_bookings_for_service(
        session=session,
        service_id=service_id
    )

    if has_bookings:
        raise ValueError(
            "Неможливо видалити послугу, оскільки з нею пов'язані записи. "
            "Деактивуйте її натомість."
        )

    deleted_service = await delete_service_repository(
        session=session,
        service_id=service_id
    )

    if deleted_service is None:
        raise ValueError("Не вдалося видалити послугу")

    return deleted_service

async def change_service_status(
    session: AsyncSession,
    service_id: int
) -> Service:
    if type(service_id) is not int or service_id <= 0:
        raise ValueError("ID послуги має бути додатним цілим числом")

    service = await get_service(
        session=session,
        service_id=service_id
    )

    if service is None:
        raise ValueError("Послугу не знайдено")

    service.is_active = not service.is_active

    await session.flush()

    return service

async def change_service_masters(
    session: AsyncSession,
    service_id: int,
    master_ids: list[int]
) -> Service:

    # Перевірка ID послуги
    if type(service_id) is not int or service_id <= 0:
        raise ValueError("ID послуги має бути додатним цілим числом")

    # Перевірка типу списку
    if not isinstance(master_ids, list):
        raise ValueError("Список майстрів некоректний")

    # Перевірка ID майстрів
    if any(
        type(master_id) is not int or master_id <= 0
        for master_id in master_ids
    ):
        raise ValueError("ID майстрів повинні бути додатними цілими числами")

    # Усуваємо дублікати
    master_ids = list(dict.fromkeys(master_ids))

    # Перевіряємо існування послуги
    service = await get_service(
        session=session,
        service_id=service_id
    )

    if service is None:
        raise ValueError("Послугу не знайдено")

    # Отримуємо всіх активних майстрів
    active_masters = await get_active_masters(
        session=session
    )

    active_master_ids = {
        master.id for master in active_masters
    }

    # Перевіряємо, що всі обрані майстри активні
    if not set(master_ids).issubset(active_master_ids):
        raise ValueError(
            "Серед обраних є неіснуючі або неактивні майстри"
        )

    # Оновлюємо зв'язки
    success = await update_service_masters(
        session=session,
        service_id=service_id,
        master_ids=master_ids
    )

    if not success:
        raise ValueError("Не вдалося оновити майстрів послуги")

    return service