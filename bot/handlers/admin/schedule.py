
import re
from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext

from sqlalchemy.exc import SQLAlchemyError

from database.engine import async_session

from bot.filters.admin import AdminFilter

from bot.keyboards.admin import (
    get_admin_keyboard,
    get_cancel_keyboard
)

from bot.states.admin import AdminScheduleStates

from services.master import get_all_masters, get_master
from services.master_schedule import get_schedule, update_schedule


router = Router()


WEEKDAYS = {
    0: "Понеділок",
    1: "Вівторок",
    2: "Середа",
    3: "Четвер",
    4: "П'ятниця",
    5: "Субота",
    6: "Неділя"
}

WEEKDAYS_REVERSE = {
    name: day
    for day, name in WEEKDAYS.items()
}


# Перевірка формату HH:MM
def parse_time(text: str):
    if not re.fullmatch(r"\d{2}:\d{2}", text):
        return None

    try:
        return datetime.strptime(text, "%H:%M").time()

    except ValueError:
        return None


# --------------------------------------------------
# Перегляд графіка
# --------------------------------------------------

@router.message(
    F.text == "🕒 Робочий графік",
    AdminFilter()
)
async def start_schedule_management(
    message: Message,
    state: FSMContext
):
    try:
        async with async_session() as session:
            masters = await get_all_masters(session)

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати список майстрів. "
            "Спробуйте пізніше."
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
        text += (
            f"🆔 ID: {master.id}\n"
            f"👤 Ім'я: {master.name}\n\n"
        )

    await state.update_data(mode="view")

    await state.set_state(
        AdminScheduleStates.choosing_master
    )

    await message.answer(
        text,
        reply_markup=get_cancel_keyboard(),
        parse_mode="Markdown"
    )

    await message.answer(
        "Введіть ID майстра, графік якого потрібно переглянути:"
    )


# --------------------------------------------------
# Налаштування графіка
# --------------------------------------------------

@router.message(
    F.text == "⚙️ Налаштувати графік",
    AdminFilter()
)
async def start_schedule_edit(
    message: Message,
    state: FSMContext
):
    try:
        async with async_session() as session:
            masters = await get_all_masters(session)

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати список майстрів. "
            "Спробуйте пізніше."
        )
        return

    if not masters:
        await message.answer(
            "Список майстрів порожній.",
            reply_markup=get_admin_keyboard()
        )
        return

    text = "👨‍💼 **Оберіть майстра для налаштування графіка:**\n\n"

    for master in masters:
        text += (
            f"🆔 ID: {master.id}\n"
            f"👤 Ім'я: {master.name}\n\n"
        )

    await state.update_data(mode="edit")

    await state.set_state(
        AdminScheduleStates.choosing_master
    )

    await message.answer(
        text,
        reply_markup=get_cancel_keyboard(),
        parse_mode="Markdown"
    )

    await message.answer(
        "Введіть ID майстра:"
    )


# --------------------------------------------------
# Спільний обробник вибору майстра
# --------------------------------------------------

@router.message(
    AdminScheduleStates.choosing_master,
    AdminFilter()
)
async def choose_schedule_master(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "❌ Введіть ID майстра числом."
        )
        return

    raw_id = message.text.strip()

    if not raw_id.isdigit() or int(raw_id) <= 0:
        await message.answer(
            "❌ ID має бути додатним цілим числом. "
            "Спробуйте ще раз:"
        )
        return

    master_id = int(raw_id)

    data = await state.get_data()
    mode = data.get("mode")

    try:
        async with async_session() as session:
            master = await get_master(
                session=session,
                master_id=master_id
            )

            if master is None:
                await message.answer(
                    "❌ Майстра не знайдено. Введіть інший ID:"
                )
                return

            master_name = master.name

            # Режим перегляду
            if mode == "view":
                schedule = await get_schedule(
                    session=session,
                    master_id=master_id
                )

            # Режим налаштування
            elif mode == "edit":
                await state.update_data(
                    master_id=master_id,
                    master_name=master_name
                )

            else:
                await state.clear()

                await message.answer(
                    "❌ Невідомий режим роботи. "
                    "Почніть спочатку.",
                    reply_markup=get_admin_keyboard()
                )
                return

    except ValueError as error:
        await message.answer(
            f"❌ {error}\nВведіть інший ID:"
        )
        return

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати інформацію про майстра. "
            "Спробуйте пізніше.",
            reply_markup=get_admin_keyboard()
        )
        await state.clear()
        return

    # Показ графіка
    if mode == "view":
        schedule_by_day = {
            item.weekday: item
            for item in schedule
        }

        text = f"🕒 **Графік майстра {master_name}**\n\n"

        for weekday, weekday_name in WEEKDAYS.items():
            day_schedule = schedule_by_day.get(weekday)

            if day_schedule is None:
                day_text = "Не налаштовано"

            elif day_schedule.is_day_off:
                day_text = "Вихідний"

            else:
                start = day_schedule.start_time.strftime("%H:%M")
                end = day_schedule.end_time.strftime("%H:%M")

                day_text = f"{start} – {end}"

            text += f"{weekday_name}: {day_text}\n"

        await state.clear()

        await message.answer(
            text,
            reply_markup=get_admin_keyboard(),
            parse_mode="Markdown"
        )

    # Перехід до налаштування
    elif mode == "edit":
        await state.set_state(
            AdminScheduleStates.choosing_weekday
        )

        keyboard = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text=day)]
                for day in WEEKDAYS_REVERSE
            ] + [
                [KeyboardButton(text="❌ Скасувати")]
            ],
            resize_keyboard=True
        )

        await message.answer(
            f"✅ Обрано майстра: {master_name}\n\n"
            "Оберіть день тижня, для якого потрібно налаштувати графік:",
            reply_markup=keyboard
        )


# --------------------------------------------------
# Вибір дня тижня
# --------------------------------------------------

@router.message(
    AdminScheduleStates.choosing_weekday,
    AdminFilter()
)
async def choose_schedule_weekday(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "❌ Оберіть день тижня за допомогою кнопок."
        )
        return

    weekday = WEEKDAYS_REVERSE.get(message.text.strip())

    if weekday is None:
        await message.answer(
            "❌ Некоректний день тижня. "
            "Оберіть один із запропонованих варіантів."
        )
        return

    await state.update_data(weekday=weekday)

    await state.set_state(
        AdminScheduleStates.choosing_day_type
    )

    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🟢 Робочий день")],
            [KeyboardButton(text="🔴 Вихідний")],
            [KeyboardButton(text="❌ Скасувати")]
        ],
        resize_keyboard=True
    )

    await message.answer(
        f"✅ Обрано: {message.text}\n\n"
        "Оберіть тип дня:",
        reply_markup=keyboard
    )


# --------------------------------------------------
# Вибір типу дня
# --------------------------------------------------

@router.message(
    AdminScheduleStates.choosing_day_type,
    AdminFilter()
)
async def choose_schedule_day_type(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "❌ Оберіть тип дня за допомогою кнопок."
        )
        return

    day_type = message.text.strip()

    if day_type == "🔴 Вихідний":
        data = await state.get_data()

        try:
            async with async_session() as session:
                try:
                    await update_schedule(
                        session=session,
                        master_id=data["master_id"],
                        weekday=data["weekday"],
                        is_day_off=True
                    )

                    await session.commit()

                except Exception:
                    await session.rollback()
                    raise

        except ValueError as error:
            await state.clear()

            await message.answer(
                f"❌ {error}",
                reply_markup=get_admin_keyboard()
            )
            return

        except SQLAlchemyError:
            await state.clear()

            await message.answer(
                "❌ Не вдалося зберегти графік. "
                "Спробуйте пізніше.",
                reply_markup=get_admin_keyboard()
            )
            return

        await state.clear()

        await message.answer(
            "🔴 Вихідний успішно встановлено!",
            reply_markup=get_admin_keyboard()
        )

    elif day_type == "🟢 Робочий день":
        await state.set_state(
            AdminScheduleStates.waiting_for_start_time
        )

        await message.answer(
            "🕒 Введіть час початку роботи у форматі HH:MM:",
            reply_markup=get_cancel_keyboard()
        )

    else:
        await message.answer(
            "❌ Оберіть один із запропонованих варіантів."
        )


# --------------------------------------------------
# Введення початку роботи
# --------------------------------------------------

@router.message(
    AdminFilter(),
    AdminScheduleStates.waiting_for_start_time
)
async def process_schedule_start_time(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "❌ Введіть час у форматі HH:MM."
        )
        return

    start_time = parse_time(message.text.strip())

    if start_time is None:
        await message.answer(
            "❌ Неправильний формат часу.\n\n"
            "Введіть час у форматі HH:MM.\n"
            "Наприклад: 09:00 або 18:30."
        )
        return

    await state.update_data(
        start_time=start_time.strftime("%H:%M")
    )

    await state.set_state(
        AdminScheduleStates.waiting_for_end_time
    )

    await message.answer(
        "🕒 Введіть час завершення роботи.\n\n"
        "Формат: HH:MM\n"
        "Наприклад: 18:00."
    )


# --------------------------------------------------
# Введення завершення роботи та збереження графіка
# --------------------------------------------------

@router.message(
    AdminFilter(),
    AdminScheduleStates.waiting_for_end_time
)
async def process_schedule_end_time(
    message: Message,
    state: FSMContext
):
    if not message.text:
        await message.answer(
            "❌ Введіть час у форматі HH:MM."
        )
        return

    end_time = parse_time(message.text.strip())

    if end_time is None:
        await message.answer(
            "❌ Неправильний формат часу.\n\n"
            "Введіть час у форматі HH:MM.\n"
            "Наприклад: 18:00."
        )
        return

    data = await state.get_data()

    start_time_str = data.get("start_time")

    if not start_time_str:
        await state.clear()

        await message.answer(
            "❌ Не вдалося отримати час початку роботи. "
            "Спробуйте налаштувати графік ще раз.",
            reply_markup=get_admin_keyboard()
        )
        return

    start_time = parse_time(start_time_str)

    if start_time is None:
        await state.clear()

        await message.answer(
            "❌ Дані часу пошкоджені. "
            "Почніть налаштування графіка знову.",
            reply_markup=get_admin_keyboard()
        )
        return

    if end_time <= start_time:
        await message.answer(
            "❌ Час завершення повинен бути пізніше "
            "за час початку.\n\n"
            "Спробуйте ще раз."
        )
        return

    master_id = data.get("master_id")
    weekday = data.get("weekday")
    master_name = data.get("master_name")

    if (
        not isinstance(master_id, int)
        or not isinstance(weekday, int)
        or weekday not in range(7)
        or not master_name
    ):
        await state.clear()

        await message.answer(
            "❌ Дані налаштування графіка втрачені. "
            "Почніть налаштування ще раз.",
            reply_markup=get_admin_keyboard()
        )
        return

    try:
        async with async_session() as session:
            try:
                await update_schedule(
                    session=session,
                    master_id=master_id,
                    weekday=weekday,
                    start_time=start_time,
                    end_time=end_time,
                    is_day_off=False
                )

                await session.commit()

            except ValueError:
                await session.rollback()
                raise

            except SQLAlchemyError:
                await session.rollback()
                raise

    except ValueError as error:
        await state.clear()

        await message.answer(
            f"❌ Помилка: {error}",
            reply_markup=get_admin_keyboard()
        )
        return

    except SQLAlchemyError:
        await state.clear()

        await message.answer(
            "❌ Помилка бази даних. "
            "Не вдалося зберегти графік.",
            reply_markup=get_admin_keyboard()
        )
        return

    await state.clear()

    await message.answer(
        "✅ Робочий графік оновлено!\n\n"
        f"👤 Майстер: {master_name}\n"
        f"📅 День: {WEEKDAYS[weekday]}\n"
        f"🕒 Час: {start_time.strftime('%H:%M')} – "
        f"{end_time.strftime('%H:%M')}",
        reply_markup=get_admin_keyboard()
    )
