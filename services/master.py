
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Master

from database.repositories.master import assign_masters_to_service
from database.repositories.master import delete_master as delete_master_repository

from database.repositories import (
    get_active_masters,
    get_master_by_id,
    get_masters_by_service,
    create_master,
    get_all_masters as repo_get_all_masters,
    update_master as repo_update_master,
    update_master_status as repo_update_master_status
)

from services.service import get_service


# Отримати всіх активних майстрів
async def get_masters(
    session: AsyncSession
) -> list[Master]:

    return await get_active_masters(session)


# Отримати майстра за ID
async def get_master(
    session: AsyncSession,
    master_id: int
) -> Master | None:

    return await get_master_by_id(session, master_id)


# Отримати майстрів для послуги
async def get_masters_for_service(
    session: AsyncSession,
    service_id: int
) -> list[Master]:

    return await get_masters_by_service(session, service_id)


# Отримати всіх майстрів
async def get_all_masters(
    session: AsyncSession
) -> list[Master]:

    return await repo_get_all_masters(session=session)


# Додати нового майстра
async def add_master(
    session: AsyncSession,
    name: str,
    description: str | None = None,
    phone: str | None = None
) -> Master:

    name, description, phone = _validate_master_data(
        name=name,
        description=description,
        phone=phone
    )

    return await create_master(
        session=session,
        name=name,
        description=description,
        phone=phone
    )


# Спільна валідація даних майстра
def _validate_master_data(
    name: str,
    description: str | None,
    phone: str | None
) -> tuple[str, str | None, str | None]:

    if not isinstance(name, str):
        raise ValueError("Ім'я має бути рядком.")

    name = name.strip()

    if not name:
        raise ValueError("Ім'я не може бути порожнім.")

    if len(name) > 128:
        raise ValueError("Ім'я не може перевищувати 128 символів.")

    if description is not None:
        if not isinstance(description, str):
            raise ValueError("Опис має бути рядком.")

        description = description.strip() or None

    if phone is not None:
        if not isinstance(phone, str):
            raise ValueError("Телефон має бути рядком.")

        phone = phone.strip() or None

        if phone is not None and len(phone) > 20:
            raise ValueError("Телефон не може перевищувати 20 символів.")

    return name, description, phone


# Редагувати дані майстра
async def edit_master(
    session: AsyncSession,
    master_id: int,
    name: str,
    description: str | None,
    phone: str | None
) -> Master:

    name, description, phone = _validate_master_data(
        name=name,
        description=description,
        phone=phone
    )

    master = await repo_update_master(
        session=session,
        master_id=master_id,
        name=name,
        description=description,
        phone=phone
    )

    if master is None:
        raise ValueError("Майстра не знайдено")

    return master


# Змінити статус майстра
async def change_master_status(
    session: AsyncSession,
    master_id: int,
    is_active: bool
) -> Master:

    if type(master_id) is not int or master_id <= 0:
        raise ValueError("ID майстра має бути додатним цілим числом.")

    if type(is_active) is not bool:
        raise ValueError("Статус має бути булевим значенням.")

    master = await repo_update_master_status(
        session=session,
        master_id=master_id,
        is_active=is_active
    )

    if master is None:
        raise ValueError("Майстра не знайдено")

    return master


# Прив'язати майстрів до послуги
async def assign_masters(
    session: AsyncSession,
    service_id: int,
    master_ids: list[int]
) -> None:

    if type(service_id) is not int or service_id <= 0:
        raise ValueError("ID послуги має бути додатним цілим числом")

    if not isinstance(master_ids, list):
        raise ValueError("Список майстрів має бути списком ID")

    if not master_ids:
        raise ValueError("Оберіть хоча б одного майстра")

    if any(
        type(master_id) is not int or master_id <= 0
        for master_id in master_ids
    ):
        raise ValueError("Некоректний ID майстра")

    service = await get_service(
        session=session,
        service_id=service_id
    )

    if service is None:
        raise ValueError("Послугу не знайдено")

    active_masters = await get_active_masters(session)

    active_master_ids = {
        master.id for master in active_masters
    }

    selected_ids = set(master_ids)

    if not selected_ids.issubset(active_master_ids):
        raise ValueError(
            "Один або декілька майстрів не існують або неактивні"
        )

    await assign_masters_to_service(
        session=session,
        service_id=service_id,
        master_ids=list(selected_ids)
    )

async def remove_master(
    session: AsyncSession,
    master_id: int
) -> tuple[bool, str]:

    if type(master_id) is not int or master_id <= 0:
        raise ValueError("ID майстра має бути додатним цілим числом.")

    deleted = await delete_master_repository(
        session=session,
        master_id=master_id
    )

    if not deleted:
        return (
            False,
            "Майстра не знайдено або він має історію записів. "
            "Перевірте майстра або деактивуйте його."
        )

    return True, "Майстра успішно видалено."