from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy.exc import SQLAlchemyError

from bot.filters.admin import AdminFilter
from database.engine import async_session

from services.master import (
    get_all_masters,
    add_master,
    get_master,
    edit_master,
    change_master_status,
    remove_master
)

from aiogram.fsm.context import FSMContext

from bot.states.admin import (
    AdminMasterStates,
    AdminEditMasterStates,
    AdminMasterStatusStates,
    AdminDeleteMasterStates,
)

from bot.keyboards.admin import get_cancel_keyboard, get_admin_keyboard

router = Router()


@router.message(
    F.text == "👨‍💼 Керування майстрами",
    AdminFilter()
)
async def show_all_masters(message: Message):

    try:
        async with async_session() as session:
            masters = await get_all_masters(session=session)

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати список майстрів. Спробуйте пізніше."
        )
        return

    if not masters:
        await message.answer("📭 Майстрів поки немає.")
        return

    text = ["👨‍💼 **Список усіх майстрів:**\n"]

    for master in masters:

        description = master.description or "—"
        phone = master.phone or "—"

        status = (
            "🟢 активний"
            if master.is_active
            else "🔴 неактивний"
        )

        text.append(
            f"🆔 ID: {master.id}\n"
            f"👤 Ім'я: {master.name}\n"
            f"📝 Опис: {description}\n"
            f"📞 Телефон: {phone}\n"
            f"Статус: {status}\n"
        )

    await message.answer(
        "\n".join(text),
        parse_mode="Markdown"
    )

@router.message(
    F.text == "➕ Додати майстра",
    AdminFilter()
)
async def start_add_master(
    message: Message,
    state: FSMContext
):

    await state.set_state(
        AdminMasterStates.waiting_for_name
    )

    await message.answer(
        "👤 Введіть ім'я нового майстра:",
        reply_markup=get_cancel_keyboard()
    )

@router.message(
    AdminMasterStates.waiting_for_name,
    AdminFilter()
)
async def process_master_name(
    message: Message,
    state: FSMContext
):

    if not message.text:
        await message.answer("❌ Будь ласка, введіть ім'я текстом.")
        return

    name = message.text.strip()

    if not name:
        await message.answer(
            "❌ Ім'я не може бути порожнім. Введіть ім'я ще раз:"
        )
        return

    if len(name) > 128:
        await message.answer(
            "❌ Ім'я не може перевищувати 128 символів. Спробуйте ще раз:"
        )
        return

    await state.update_data(name=name)

    await state.set_state(
        AdminMasterStates.waiting_for_description
    )

    await message.answer(
        "📝 Введіть опис майстра або напишіть /skip:"
    )

@router.message(
    AdminMasterStates.waiting_for_description,
    AdminFilter()
)
async def process_master_description(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "❌ Будь ласка, введіть опис текстом або /skip:"
        )
        return

    description = message.text.strip()

    if description == "/skip":
        description = None

    elif not description:
        await message.answer(
            "❌ Опис не може бути порожнім. Введіть опис або /skip:"
        )
        return

    await state.update_data(description=description)

    await state.set_state(
        AdminMasterStates.waiting_for_phone
    )

    await message.answer(
        "📞 Введіть номер телефону майстра або /skip:",
        reply_markup=get_cancel_keyboard()
    )

@router.message(
    AdminMasterStates.waiting_for_phone,
    AdminFilter()
)
async def process_master_phone(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "❌ Будь ласка, введіть номер телефону текстом або /skip:"
        )
        return

    phone = message.text.strip()

    if phone == "/skip":
        phone = None

    elif not phone:
        await message.answer(
            "❌ Номер телефону не може бути порожнім. Введіть номер або /skip:"
        )
        return

    elif len(phone) > 20:
        await message.answer(
            "❌ Номер телефону не може перевищувати 20 символів."
        )
        return

    await state.update_data(phone=phone)

    data = await state.get_data()

    try:
        async with async_session() as session:
            try:
                master = await add_master(
                    session=session,
                    name=data["name"],
                    description=data["description"],
                    phone=data["phone"]
                )

                await session.commit()

            except Exception:
                await session.rollback()
                raise

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося створити майстра. Спробуйте пізніше."
        )
        return

    except ValueError as error:
        await message.answer(f"❌ {error}")
        return

    await state.clear()

    description = data["description"] or "—"
    phone = data["phone"] or "—"

    await message.answer(
        "✅ **Майстра успішно створено!**\n\n"
        f"🆔 ID: {master.id}\n"
        f"👤 Ім'я: {data['name']}\n"
        f"📝 Опис: {description}\n"
        f"📞 Телефон: {phone}",
        reply_markup=get_admin_keyboard(),
        parse_mode="Markdown"
    )

@router.message(
    F.text == "✏️ Редагувати майстра",
    AdminFilter()
)
async def start_edit_master(
    message: Message,
    state: FSMContext
):
    try:
        async with async_session() as session:
            masters = await get_all_masters(session=session)

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати список майстрів. Спробуйте пізніше."
        )
        return

    if not masters:
        await message.answer("📭 Майстрів поки немає.")
        return

    text = ["👨‍💼 **Оберіть майстра для редагування:**\n"]

    for master in masters:
        status = (
            "🟢 активний"
            if master.is_active
            else "🔴 неактивний"
        )

        phone = master.phone or "—"

        text.append(
            f"🆔 ID: {master.id}\n"
            f"👤 Ім'я: {master.name}\n"
            f"📞 Телефон: {phone}\n"
            f"Статус: {status}\n"
        )

    await state.set_state(
        AdminEditMasterStates.choosing_master
    )

    await message.answer(
        "\n".join(text),
        parse_mode="Markdown",
        reply_markup=get_cancel_keyboard()
    )

    await message.answer(
        "Введіть ID майстра, якого потрібно редагувати:"
    )

@router.message(
    AdminEditMasterStates.choosing_master,
    AdminFilter()
)
async def choose_master(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer("❌ Введіть ID числом.")
        return

    try:
        master_id = int(message.text.strip())
    except ValueError:
        await message.answer(
            "❌ ID має бути цілим числом. Спробуйте ще раз:"
        )
        return

    if master_id <= 0:
        await message.answer(
            "❌ ID має бути додатним числом. Спробуйте ще раз:"
        )
        return

    try:
        async with async_session() as session:
            master = await get_master(
                session=session,
                master_id=master_id
            )

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати майстра. Спробуйте пізніше."
        )
        return

    if master is None:
        await message.answer(
            "❌ Майстра з таким ID не знайдено. Введіть ID ще раз:"
        )
        return

    await state.update_data(master_id=master.id)

    await state.set_state(
        AdminEditMasterStates.editing_name
    )

    await message.answer(
        f"👤 Поточне ім'я: {master.name}\n\n"
        "Введіть нове ім'я майстра:",
        reply_markup=get_cancel_keyboard()
    )

@router.message(
    AdminEditMasterStates.editing_name,
    AdminFilter()
)
async def edit_master_name(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer("❌ Введіть ім'я текстом.")
        return

    name = message.text.strip()

    if not name:
        await message.answer(
            "❌ Ім'я не може бути порожнім. Введіть ще раз:"
        )
        return

    if len(name) > 128:
        await message.answer(
            "❌ Ім'я не може перевищувати 128 символів."
        )
        return

    await state.update_data(name=name)

    await state.set_state(
        AdminEditMasterStates.editing_description
    )

    await message.answer(
        "📝 Введіть новий опис майстра або /skip:",
        reply_markup=get_cancel_keyboard()
    )

@router.message(
    AdminEditMasterStates.editing_description,
    AdminFilter()
)
async def edit_master_description(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "❌ Введіть опис текстом або /skip."
        )
        return

    description = message.text.strip()

    if description == "/skip":
        description = None

    elif not description:
        await message.answer(
            "❌ Опис не може бути порожнім. Введіть опис або /skip:"
        )
        return

    await state.update_data(description=description)

    await state.set_state(
        AdminEditMasterStates.editing_phone
    )

    await message.answer(
        "📞 Введіть новий номер телефону або /skip:",
        reply_markup=get_cancel_keyboard()
    )

@router.message(
    AdminEditMasterStates.editing_phone,
    AdminFilter()
)
async def edit_master_phone(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "❌ Введіть номер телефону текстом або /skip."
        )
        return

    phone = message.text.strip()

    if phone == "/skip":
        phone = None

    elif not phone:
        await message.answer(
            "❌ Телефон не може бути порожнім. Введіть номер або /skip:"
        )
        return

    elif len(phone) > 20:
        await message.answer(
            "❌ Телефон не може перевищувати 20 символів."
        )
        return

    await state.update_data(phone=phone)

    data = await state.get_data()

    try:
        async with async_session() as session:
            try:
                master = await edit_master(
                    session=session,
                    master_id=data["master_id"],
                    name=data["name"],
                    description=data["description"],
                    phone=data["phone"]
                )

                await session.commit()

            except Exception:
                await session.rollback()
                raise

    except ValueError as error:
        await message.answer(f"❌ {error}")
        return

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося оновити майстра. Спробуйте пізніше."
        )
        return

    await state.clear()

    description = data["description"] or "—"
    phone = data["phone"] or "—"

    await message.answer(
        "✅ **Дані майстра успішно оновлено!**\n\n"
        f"🆔 ID: {data['master_id']}\n"
        f"👤 Ім'я: {data['name']}\n"
        f"📝 Опис: {description}\n"
        f"📞 Телефон: {phone}",
        reply_markup=get_admin_keyboard(),
        parse_mode="Markdown"
    )

@router.message(
    F.text == "🔄 Змінити статус майстра",
    AdminFilter()
)
async def start_change_master_status(
    message: Message,
    state: FSMContext
):
    try:
        async with async_session() as session:
            masters = await get_all_masters(session)

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати список майстрів. Спробуйте пізніше."
        )
        return

    if not masters:
        await message.answer(
            "Список майстрів порожній.",
            reply_markup=get_admin_keyboard()
        )
        return

    text = "👨‍💼 **Список майстрів:**\n\n"

    for master in masters:
        status = "🟢 Активний" if master.is_active else "🔴 Неактивний"

        text += (
            f"🆔 ID: {master.id}\n"
            f"👤 Ім'я: {master.name}\n"
            f"Статус: {status}\n\n"
        )

    await state.set_state(
        AdminMasterStatusStates.choosing_master
    )

    await message.answer(
        text,
        reply_markup=get_cancel_keyboard(),
        parse_mode="Markdown"
    )

    await message.answer("Введіть ID майстра, статус якого потрібно змінити:")

@router.message(
    AdminMasterStatusStates.choosing_master,
    AdminFilter()
)
async def change_master_status_handler(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer("❌ Введіть ID майстра числом.")
        return

    raw_id = message.text.strip()

    if not raw_id.isdigit() or int(raw_id) <= 0:
        await message.answer(
            "❌ ID має бути додатним цілим числом. Спробуйте ще раз:"
        )
        return

    master_id = int(raw_id)

    try:
        async with async_session() as session:
            try:
                master = await get_master(
                    session=session,
                    master_id=master_id
                )

                if master is None:
                    await message.answer(
                        "❌ Майстра з таким ID не знайдено. Введіть інший ID:"
                    )
                    return

                new_status = not master.is_active
                master_name = master.name

                await change_master_status(
                    session=session,
                    master_id=master_id,
                    is_active=new_status
                )

                await session.commit()

            except Exception:
                await session.rollback()
                raise

    except ValueError as error:
        await message.answer(f"❌ {error}")
        return

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося змінити статус майстра. Спробуйте пізніше."
        )
        return

    await state.clear()

    if new_status:
        result_text = f"🟢 Майстра {master_name} активовано."
    else:
        result_text = f"🔴 Майстра {master_name} деактивовано."

    await message.answer(
        result_text,
        reply_markup=get_admin_keyboard()
    )


@router.message(
    F.text == "🗑 Видалити майстра",
    AdminFilter()
)
async def start_delete_master(
    message: Message,
    state: FSMContext
):
    try:
        async with async_session() as session:
            masters = await get_all_masters(session=session)

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати список майстрів. Спробуйте пізніше."
        )
        return

    if not masters:
        await message.answer(
            "📭 Немає майстрів для видалення.",
            reply_markup=get_admin_keyboard()
        )
        return

    text = ["🗑 Список майстрів:\n"]

    for master in masters:
        status = "🟢 Активний" if master.is_active else "🔴 Неактивний"

        text.append(
            f"🆔 ID: {master.id}\n"
            f"👤 Ім'я: {master.name}\n"
            f"Статус: {status}\n"
        )

    await state.set_state(
        AdminDeleteMasterStates.choosing_master
    )

    await message.answer(
        "\n".join(text),
        reply_markup=get_cancel_keyboard()
    )

    await message.answer("Введіть ID майстра, якого потрібно видалити:")


@router.message(
    AdminDeleteMasterStates.choosing_master,
    AdminFilter()
)
async def choose_master_for_deletion(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer("❌ Введіть ID майстра текстом.")
        return

    raw_id = message.text.strip()

    if raw_id == "❌ Скасувати":
        await state.clear()
        await message.answer(
            "❎ Видалення скасовано.",
            reply_markup=get_admin_keyboard()
        )
        return

    if not raw_id.isdigit() or int(raw_id) <= 0:
        await message.answer(
            "❌ ID має бути додатним цілим числом. Спробуйте ще раз:"
        )
        return

    master_id = int(raw_id)

    try:
        async with async_session() as session:
            master = await get_master(
                session=session,
                master_id=master_id
            )

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати інформацію про майстра."
        )
        return

    if master is None:
        await message.answer(
            "❌ Майстра з таким ID не знайдено. Введіть інший ID:"
        )
        return

    await state.update_data(
        master_id=master.id,
        master_name=master.name
    )

    await state.set_state(
        AdminDeleteMasterStates.confirming_deletion
    )

    await message.answer(
        f"⚠️ Ви дійсно хочете видалити майстра {master.name}?\n\n"
        f"🆔 ID: {master.id}\n\n"
        "Ця дія незворотна.\n"
        "Якщо в майстра є історія записів, видалення буде заборонено.\n\n"
        "Напишіть ТАК для підтвердження або НІ для скасування.",
        reply_markup=get_cancel_keyboard()
    )


@router.message(
    AdminDeleteMasterStates.confirming_deletion,
    AdminFilter()
)
async def confirm_master_deletion(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "❌ Введіть ТАК або НІ."
        )
        return

    answer = message.text.strip().lower()

    if answer in ("ні", "нет", "no", "❌ скасувати"):
        await state.clear()

        await message.answer(
            "❎ Видалення скасовано.",
            reply_markup=get_admin_keyboard()
        )
        return

    if answer not in ("так", "да", "yes"):
        await message.answer(
            "❌ Для підтвердження напишіть ТАК, "
            "для скасування — НІ."
        )
        return

    data = await state.get_data()

    try:
        async with async_session() as session:
            try:
                deleted, result_text = await remove_master(
                    session=session,
                    master_id=data["master_id"]
                )

                if deleted:
                    await session.commit()
                else:
                    await session.rollback()

            except Exception:
                await session.rollback()
                raise

    except ValueError as error:
        await message.answer(f"❌ {error}")
        return

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося видалити майстра через помилку бази даних. "
            "Спробуйте пізніше."
        )
        return

    await state.clear()

    if deleted:
        await message.answer(
            f"✅ {result_text}\n\n"
            f"👤 Майстер: {data['master_name']}\n"
            f"🆔 ID: {data['master_id']}",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer(
            f"❌ {result_text}",
            reply_markup=get_admin_keyboard()
        )

