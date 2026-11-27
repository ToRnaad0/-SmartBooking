
from decimal import Decimal, InvalidOperation

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from sqlalchemy.exc import SQLAlchemyError

from database.engine import async_session

from bot.filters.admin import AdminFilter, AdminCallbackFilter
from bot.states.admin import AdminServiceStates, AdminEditServiceStates, AdminAssignMastersStates, AdminDeleteServiceStates
from bot.keyboards.admin import (
    get_cancel_keyboard,
    get_admin_keyboard,
    get_assign_masters_keyboard,
    get_delete_service_keyboard,
    get_service_management_keyboard,
    get_edit_service_menu_keyboard,
    get_edit_service_masters_keyboard
)

from services.service import (
    get_all_services,
    add_service,
    get_service,
    edit_service,
    remove_service,
    change_service_status,
    get_active_masters,
    change_service_masters,
)

from database.repositories.master import (
    get_active_masters,
    get_masters_by_service
)

from services.master import get_masters, assign_masters, get_masters_by_service


router = Router()


# ==========================================
# Допоміжна функція: повернення до адмінпанелі
# ==========================================

async def show_admin_panel(message: Message):
    await message.answer(
        "🔐 **Панель адміністратора**\n\n"
        "Вітаємо в адміністративній панелі SmartBooking!\n"
        "Оберіть потрібний розділ:",
        reply_markup=get_admin_keyboard(),
        parse_mode="Markdown"
    )


# ==========================================
# Скасування будь-якої операції з послугами
# ==========================================

@router.message(
    F.text == "❌ Скасувати",
    AdminFilter()
)
async def cancel_service_operation(
    message: Message,
    state: FSMContext
):
    current_state = await state.get_state()

    if current_state is None:
        return

    await state.clear()

    await message.answer("❌ Операцію скасовано.")

    await show_admin_panel(message)

# ==========================================
# Керування послугами та їхніми статусами
# ==========================================

@router.message(
    F.text == "💇 Керування послугами",
    AdminFilter()
)
async def show_all_services(
    message: Message,
    state: FSMContext
):
    await state.clear()

    try:
        async with async_session() as session:
            services = await get_all_services(session=session)

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати список послуг."
        )
        return

    if not services:
        await message.answer("📭 Послуг поки немає.")
        return

    text = ["💇 Керування послугами\n"]

    for service in services:
        status = "🟢 Активна" if service.is_active else "🔴 Неактивна"

        text.append(
            f"💇 {service.name}\n"
            f"🆔 ID: {service.id}\n"
            f"💰 Ціна: {service.price} грн\n"
            f"⏱ Тривалість: {service.duration_minutes} хв\n"
            f"Статус: {status}\n"
        )

    await message.answer(
        "\n".join(text),
        reply_markup=get_service_management_keyboard(services)
    )

# ==========================================
# Активація / деактивація послуги
# ==========================================

@router.callback_query(
    F.data.startswith("service_status:"),
    AdminCallbackFilter()
)
async def toggle_service_status(
    callback: CallbackQuery
):
    try:
        service_id = int(callback.data.split(":")[1])

        async with async_session() as session:
            service = await change_service_status(
                session=session,
                service_id=service_id
            )

            is_active = service.is_active

            await session.commit()

            services = await get_all_services(session=session)

    except ValueError as error:
        await callback.answer(
            str(error),
            show_alert=True
        )
        return

    except SQLAlchemyError:
        await callback.answer(
            "❌ Не вдалося змінити статус послуги.",
            show_alert=True
        )
        return

    text = ["💇 Керування послугами\n"]

    for item in services:
        status = "🟢 Активна" if item.is_active else "🔴 Неактивна"

        text.append(
            f"💇 {item.name}\n"
            f"🆔 ID: {item.id}\n"
            f"💰 Ціна: {item.price} грн\n"
            f"⏱ Тривалість: {item.duration_minutes} хв\n"
            f"Статус: {status}\n"
        )

    await callback.message.edit_text(
        "\n".join(text),
        reply_markup=get_service_management_keyboard(services)
    )

    status_text = (
        "активована" if is_active else "деактивована"
    )

    await callback.answer(
        f"Послуга {status_text}!"
    )


# ==========================================
# Початок створення послуги
# ==========================================

@router.message(
    F.text == "➕ Додати послугу",
    AdminFilter()
)
async def start_add_service(
    message: Message,
    state: FSMContext
):
    await state.set_state(AdminServiceStates.waiting_for_name)

    await message.answer(
        "Введіть назву послуги:",
        reply_markup=get_cancel_keyboard()
    )


# ==========================================
# Крок 1. Назва
# ==========================================

@router.message(
    AdminServiceStates.waiting_for_name,
    AdminFilter()
)
async def process_service_name(
    message: Message,
    state: FSMContext
):
    name = message.text.strip() if message.text else ""

    if not name:
        await message.answer("❌ Назва не може бути порожньою.")
        return

    if len(name) > 128:
        await message.answer(
            "❌ Назва не може перевищувати 128 символів."
        )
        return

    await state.update_data(name=name)
    await state.set_state(AdminServiceStates.waiting_for_description)

    await message.answer(
        "Введіть опис послуги або напишіть /skip, щоб пропустити."
    )


# ==========================================
# Крок 2. Опис
# ==========================================

@router.message(
    AdminServiceStates.waiting_for_description,
    AdminFilter()
)
async def process_service_description(
    message: Message,
    state: FSMContext
):
    description = message.text.strip() if message.text else ""

    if description.lower() == "/skip":
        description = None

    elif not description:
        await message.answer(
            "Введіть опис або напишіть /skip."
        )
        return

    await state.update_data(description=description)
    await state.set_state(AdminServiceStates.waiting_for_price)

    await message.answer(
        "Введіть ціну послуги у гривнях:"
    )


# ==========================================
# Крок 3. Ціна
# ==========================================

@router.message(
    AdminServiceStates.waiting_for_price,
    AdminFilter()
)
async def process_service_price(
    message: Message,
    state: FSMContext
):
    try:
        price = Decimal(message.text.strip().replace(",", "."))

        if not price.is_finite() or price <= 0:
            raise ValueError

        if price.as_tuple().exponent < -2:
            await message.answer(
                "❌ Ціна повинна містити не більше двох знаків після коми."
            )
            return

    except (InvalidOperation, ValueError, AttributeError):
        await message.answer(
            "❌ Введіть коректну додатну ціну. Наприклад: 300 або 299.50."
        )
        return

    await state.update_data(price=str(price))
    await state.set_state(AdminServiceStates.waiting_for_duration)

    await message.answer(
        "Введіть тривалість послуги у хвилинах:"
    )


# ==========================================
# Крок 4. Тривалість і створення
# ==========================================

@router.message(
    AdminServiceStates.waiting_for_duration,
    AdminFilter()
)
async def process_service_duration(
    message: Message,
    state: FSMContext
):
    try:
        duration = int(message.text.strip())

        if duration <= 0:
            raise ValueError

    except (ValueError, AttributeError):
        await message.answer(
            "❌ Тривалість повинна бути додатним цілим числом."
        )
        return

    data = await state.get_data()

    try:
        async with async_session() as session:
            service = await add_service(
                session=session,
                name=data["name"],
                description=data["description"],
                price=Decimal(data["price"]),
                duration_minutes=duration
            )

            await session.commit()

            service_id = service.id

    except ValueError as error:
        await message.answer(f"❌ {error}")
        return

    except SQLAlchemyError:
        await message.answer(
            "❌ Помилка бази даних. Не вдалося створити послугу."
        )
        return

    try:
        async with async_session() as session:
            masters = await get_masters(session)

    except SQLAlchemyError:
        await state.clear()
        await message.answer(
            "✅ Послугу створено, але не вдалося завантажити список майстрів."
        )
        await show_admin_panel(message)
        return

    if not masters:
        await state.clear()
        await message.answer(
            "✅ Послугу створено!\n\n"
            "⚠️ Наразі немає активних майстрів. "
            "Прив'язати їх можна буде пізніше."
        )
        await show_admin_panel(message)
        return

    await state.update_data(
        service_id=service_id,
        selected_master_ids=[]
    )

    await state.set_state(
        AdminAssignMastersStates.choosing_masters
    )

    await message.answer(
        f"✅ Послугу «{data['name']}» створено!\n\n"
        "Тепер оберіть майстрів, які надаватимуть цю послугу.\n"
        "Можна вибрати декількох:",
        reply_markup=get_assign_masters_keyboard(
            masters=masters,
            selected_ids=set()
        )
    )


# ==========================================
# Початок редагування послуги
# ==========================================

@router.message(
    F.text == "✏️ Редагувати послугу",
    AdminFilter()
)
async def start_edit_service(
    message: Message,
    state: FSMContext
):
    try:
        async with async_session() as session:
            services = await get_all_services(session=session)

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати список послуг. Спробуйте пізніше."
        )
        return

    if not services:
        await message.answer("📭 Послуг поки немає.")
        return

    text = ["✏️ **Оберіть послугу для редагування:**\n"]

    for service in services:
        status = "🟢 активна" if service.is_active else "🔴 неактивна"

        text.append(
            f"**ID: {service.id}** — {service.name}\n"
            f"💰 Ціна: {service.price} грн\n"
            f"⏱ Тривалість: {service.duration_minutes} хв\n"
            f"Статус: {status}\n"
        )

    await state.set_state(AdminEditServiceStates.choosing_service)

    await message.answer(
        "\n".join(text),
        parse_mode="Markdown",
        reply_markup=get_cancel_keyboard()
    )


# ==========================================
# Вибір послуги
# ==========================================

@router.message(
    AdminEditServiceStates.choosing_service,
    AdminFilter()
)
async def choose_service(
    message: Message,
    state: FSMContext
):
    try:
        service_id = int(message.text.strip())

        if service_id <= 0:
            raise ValueError

    except (ValueError, AttributeError):
        await message.answer(
            "❌ Введіть коректний ID послуги."
        )
        return

    try:
        async with async_session() as session:
            service = await get_service(
                session=session,
                service_id=service_id
            )

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати послугу. Спробуйте пізніше."
        )
        return

    if service is None:
        await message.answer(
            "❌ Послугу з таким ID не знайдено. Спробуйте ще раз."
        )
        return

    await state.update_data(service_id=service.id)

    await state.set_state(
        AdminEditServiceStates.choosing_action
    )

    await message.answer(
        f"💇 Послуга: {service.name}\n\n"
        "Що бажаєте змінити?",
        reply_markup=get_edit_service_menu_keyboard()
    )


# ==========================================
# Редагування назви
# ==========================================

@router.message(
    AdminEditServiceStates.editing_name,
    AdminFilter()
)
async def edit_service_name(
    message: Message,
    state: FSMContext
):
    name = message.text.strip() if message.text else ""

    if not name:
        await message.answer("❌ Назва не може бути порожньою.")
        return

    if len(name) > 128:
        await message.answer(
            "❌ Назва не може перевищувати 128 символів."
        )
        return

    await state.update_data(name=name)
    await state.set_state(AdminEditServiceStates.editing_description)

    await message.answer(
        "📝 Введіть новий опис послуги.\n\n"
        "Якщо хочете видалити опис, введіть /skip:",
        reply_markup=get_cancel_keyboard()
    )


# ==========================================
# Редагування опису
# ==========================================

@router.message(
    AdminEditServiceStates.editing_description,
    AdminFilter()
)
async def edit_service_description(
    message: Message,
    state: FSMContext
):
    description = message.text.strip() if message.text else ""

    if description == "/skip":
        description = None

    elif not description:
        await message.answer(
            "❌ Опис не може бути порожнім. "
            "Введіть опис або /skip."
        )
        return

    await state.update_data(description=description)
    await state.set_state(AdminEditServiceStates.editing_price)

    await message.answer(
        "💰 Введіть нову ціну послуги (наприклад, 350 або 350.50):",
        reply_markup=get_cancel_keyboard()
    )


# ==========================================
# Редагування ціни
# ==========================================

@router.message(
    AdminEditServiceStates.editing_price,
    AdminFilter()
)
async def edit_service_price(
    message: Message,
    state: FSMContext
):
    try:
        price = Decimal(message.text.strip().replace(",", "."))

        if not price.is_finite() or price <= 0:
            raise ValueError

        if price.as_tuple().exponent < -2:
            raise ValueError

    except (InvalidOperation, ValueError, AttributeError):
        await message.answer(
            "❌ Некоректна ціна.\n"
            "Введіть додатне число з максимум двома знаками після коми."
        )
        return

    await state.update_data(price=str(price))
    await state.set_state(AdminEditServiceStates.editing_duration)

    await message.answer(
        "⏱ Введіть нову тривалість послуги у хвилинах:",
        reply_markup=get_cancel_keyboard()
    )


# ==========================================
# Редагування тривалості та збереження
# ==========================================

@router.message(
    AdminEditServiceStates.editing_duration,
    AdminFilter()
)
async def edit_service_duration(
    message: Message,
    state: FSMContext
):
    try:
        duration = int(message.text.strip())

        if duration <= 0:
            raise ValueError

    except (ValueError, AttributeError):
        await message.answer(
            "❌ Некоректна тривалість.\n"
            "Введіть додатне ціле число хвилин."
        )
        return

    await state.update_data(duration_minutes=duration)

    data = await state.get_data()

    try:
        async with async_session() as session:
            service = await edit_service(
                session=session,
                service_id=data["service_id"],
                name=data["name"],
                description=data["description"],
                price=Decimal(data["price"]),
                duration_minutes=data["duration_minutes"]
            )

            await session.commit()

    except ValueError as error:
        await state.clear()

        await message.answer(
            f"❌ Не вдалося відредагувати послугу: {error}"
        )
        await show_admin_panel(message)
        return

    except SQLAlchemyError:
        await state.clear()

        await message.answer(
            "❌ Помилка під час збереження змін. Спробуйте пізніше."
        )
        await show_admin_panel(message)
        return

    await state.clear()

    await message.answer(
        f"✅ Послугу успішно відредаговано!\n\n"
        f"💇 Назва: {service.name}\n"
        f"💰 Ціна: {service.price} грн\n"
        f"⏱ Тривалість: {service.duration_minutes} хв\n"
        f"📝 Опис: {service.description or 'Відсутній'}",
        reply_markup=get_admin_keyboard()
    )


# ==========================================
# Початок видалення послуги
# ==========================================

@router.message(
    F.text == "🗑 Видалити послугу",
    AdminFilter()
)
async def start_delete_service(
    message: Message,
    state: FSMContext
):
    await state.clear()

    try:
        async with async_session() as session:
            services = await get_all_services(session=session)

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати список послуг."
        )
        return

    if not services:
        await message.answer("📭 Послуг поки немає.")
        return

    text = ["🗑 Оберіть послугу для фізичного видалення:\n"]

    for service in services:
        status = "🟢 активна" if service.is_active else "🔴 неактивна"

        text.append(
            f"ID: {service.id} — {service.name}\n"
            f"💰 Ціна: {service.price} грн\n"
            f"Статус: {status}\n"
        )

    await state.set_state(
        AdminDeleteServiceStates.choosing_service
    )

    await message.answer(
        "\n".join(text),
        reply_markup=get_cancel_keyboard()
    )

# ==========================================
# Вибір послуги
# ==========================================
@router.message(
    AdminDeleteServiceStates.choosing_service,
    AdminFilter()
)
async def choose_service_for_deletion(
    message: Message,
    state: FSMContext
):
    try:
        service_id = int(message.text.strip())

        if service_id <= 0:
            raise ValueError

    except (ValueError, AttributeError):
        await message.answer("❌ Введіть коректний ID послуги.")
        return

    try:
        async with async_session() as session:
            service = await get_service(
                session=session,
                service_id=service_id
            )

            if service is not None:
                service_name = service.name
                service_price = service.price
                service_active = service.is_active

    except SQLAlchemyError:
        await message.answer("❌ Не вдалося отримати послугу.")
        return

    if service is None:
        await message.answer(
            "❌ Послугу з таким ID не знайдено."
        )
        return

    await state.update_data(service_id=service_id)

    await state.set_state(
        AdminDeleteServiceStates.confirming_deletion
    )

    status = "активна" if service_active else "неактивна"

    await message.answer(
        f"⚠️ Підтвердження фізичного видалення\n\n"
        f"💇 Послуга: {service_name}\n"
        f"💰 Ціна: {service_price} грн\n"
        f"Статус: {status}\n\n"
        "Ви впевнені, що хочете видалити цю послугу назавжди?\n\n"
        "⚠️ Якщо з послугою пов'язані записи, видалення буде заборонено.",
        reply_markup=get_delete_service_keyboard()
    )

# ==========================================
# Підтвердження деактивації послуги
# ==========================================
@router.callback_query(
    AdminDeleteServiceStates.confirming_deletion,
    F.data == "delete_service_confirm",
    AdminCallbackFilter()
)
async def confirm_service_deletion(
    callback: CallbackQuery,
    state: FSMContext
):
    data = await state.get_data()
    service_id = data.get("service_id")

    try:
        async with async_session() as session:
            service = await remove_service(
                session=session,
                service_id=service_id
            )

            service_name = service.name
            await session.commit()

    except ValueError as error:
        await state.clear()

        await callback.message.edit_reply_markup(
            reply_markup=None
        )

        await callback.message.answer(
            f"❌ {error}",
            reply_markup=get_admin_keyboard()
        )

        await callback.answer()
        return

    except SQLAlchemyError:
        await callback.answer(
            "❌ Помилка бази даних. Не вдалося видалити послугу.",
            show_alert=True
        )
        return

    await state.clear()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        f"🗑 Послугу «{service_name}» фізично видалено з бази даних.",
        reply_markup=get_admin_keyboard()
    )

    await callback.answer("Послугу видалено!")

# ==========================================
# Скасування деактивації послуги
# ==========================================

@router.callback_query(
    AdminDeleteServiceStates.confirming_deletion,
    F.data == "delete_service_cancel",
    AdminCallbackFilter()
)
async def cancel_service_deletion(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.clear()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "❌ Видалення послуги скасовано.",
        reply_markup=get_admin_keyboard()
    )

    await callback.answer("Операцію скасовано.")

@router.callback_query(
    F.data == "edit_service_info",
    AdminFilter()
)
async def edit_service_info(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.set_state(
        AdminEditServiceStates.editing_name
    )

    await callback.message.answer(
        "✏️ Введіть нову назву послуги:",
        reply_markup=get_cancel_keyboard()
    )

    await callback.answer()


@router.callback_query(
    F.data == "edit_service_masters",
    AdminFilter()
)
async def start_edit_service_masters(
    callback: CallbackQuery,
    state: FSMContext
):
    data = await state.get_data()
    service_id = data.get("service_id")

    try:
        async with async_session() as session:
            masters = await get_active_masters(session)

            assigned_masters = await get_masters_by_service(
                session=session,
                service_id=service_id
            )

    except SQLAlchemyError:
        await callback.answer(
            "Помилка отримання майстрів",
            show_alert=True
        )
        return

    selected_ids = {
        master.id for master in assigned_masters
    }

    await state.update_data(
        selected_master_ids=list(selected_ids)
    )

    await state.set_state(
        AdminEditServiceStates.choosing_masters
    )

    if not masters:
        await callback.message.answer(
            "📭 Немає активних майстрів."
        )
        await callback.answer()
        return

    await callback.message.edit_reply_markup(
        reply_markup=get_edit_service_masters_keyboard(
            masters=masters,
            selected_ids=selected_ids
        )
    )

    await callback.answer()


@router.callback_query(
    AdminEditServiceStates.choosing_masters,
    F.data.startswith("edit_service_master:"),
    AdminFilter()
)
async def toggle_edit_service_master(
    callback: CallbackQuery,
    state: FSMContext
):
    try:
        master_id = int(callback.data.split(":")[1])

        if master_id <= 0:
            raise ValueError

    except (ValueError, AttributeError, IndexError):
        await callback.answer(
            "Некоректний ID майстра",
            show_alert=True
        )
        return

    data = await state.get_data()

    selected_ids = set(data.get("selected_master_ids", []))

    if master_id in selected_ids:
        selected_ids.remove(master_id)
    else:
        selected_ids.add(master_id)

    await state.update_data(
        selected_master_ids=list(selected_ids)
    )

    try:
        async with async_session() as session:
            masters = await get_active_masters(session)

    except SQLAlchemyError:
        await callback.answer(
            "Не вдалося оновити список майстрів",
            show_alert=True
        )
        return

    await callback.message.edit_reply_markup(
        reply_markup=get_edit_service_masters_keyboard(
            masters=masters,
            selected_ids=selected_ids
        )
    )

    await callback.answer()

@router.callback_query(
    AdminEditServiceStates.choosing_masters,
    F.data == "edit_service_masters_save",
    AdminFilter()
)
async def save_edit_service_masters(
    callback: CallbackQuery,
    state: FSMContext
):
    data = await state.get_data()

    service_id = data.get("service_id")
    selected_ids = data.get("selected_master_ids", [])

    try:
        async with async_session() as session:
            service = await change_service_masters(
                session=session,
                service_id=service_id,
                master_ids=selected_ids
            )

            await session.commit()

    except ValueError as error:
        await callback.message.answer(
            f"❌ {error}"
        )
        await callback.answer()
        return

    except SQLAlchemyError:
        await callback.message.answer(
            "❌ Помилка збереження майстрів. Спробуйте пізніше."
        )
        await callback.answer()
        return

    await state.clear()

    await callback.message.edit_text(
        f"✅ Майстрів послуги **{service.name}** успішно оновлено!\n\n"
        f"👥 Кількість призначених майстрів: {len(selected_ids)}",
        parse_mode="Markdown"
    )

    await callback.message.answer(
        "Повернення до адміністративної панелі.",
        reply_markup=get_admin_keyboard()
    )

    await callback.answer("Збережено!")

@router.callback_query(
    AdminEditServiceStates.choosing_masters,
    F.data == "edit_service_masters_cancel",
    AdminFilter()
)
async def cancel_edit_service_masters(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.clear()

    await callback.message.edit_text(
        "❌ Редагування майстрів скасовано."
    )

    await callback.message.answer(
        "Адміністративна панель:",
        reply_markup=get_admin_keyboard()
    )

    await callback.answer()


@router.callback_query(
    AdminEditServiceStates.choosing_action,
    F.data == "edit_service_cancel",
    AdminFilter()
)
async def cancel_edit_service(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.clear()

    await callback.message.edit_text(
        "❌ Редагування послуги скасовано."
    )

    await callback.message.answer(
        "Адміністративна панель:",
        reply_markup=get_admin_keyboard()
    )

    await callback.answer()