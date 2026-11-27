
import logging

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram import Router
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext

from sqlalchemy.exc import IntegrityError

from database.engine import async_session
from database.repositories import get_user_by_telegram_id

from bot.states.booking import BookingStates
from bot.keyboards.booking import (
    get_dates_keyboard,
    get_slots_keyboard,
    get_confirmation_keyboard
)
from bot.callbacks.booking import BookingCallback

from services.availability import get_available_slots
from services.service import get_service
from services.master import get_master
from services.booking import add_booking


logger = logging.getLogger(__name__)

router = Router()

KYIV_TZ = ZoneInfo("Europe/Kyiv")


# Вибір дати

@router.callback_query(
    BookingStates.choosing_date,
    BookingCallback.filter()
)

#@router.callback_query(BookingCallback.filter())

async def process_booking_date(
    callback: CallbackQuery,
    callback_data: BookingCallback,
    state: FSMContext
):

    await callback.answer()

    logger.info("CALLBACK RECEIVED: %s", callback_data)
    logger.info("CURRENT FSM STATE: %s", await state.get_state())
    
    if callback.message is None:
        await callback.answer()
        return

    if callback_data.action != "choose_date":
        await callback.answer()
        return

    try:
        selected_date = date.fromisoformat(callback_data.value)
    except ValueError:
        await callback.answer(
            "Некоректна дата.",
            show_alert=True
        )
        return

    today = datetime.now(KYIV_TZ).date()

    if selected_date < today:
        await callback.answer(
            "Ця дата вже минула.",
            show_alert=True
        )
        return

    data = await state.get_data()

    service_id = data.get("service_id")
    master_id = data.get("master_id")

    if service_id is None or master_id is None:
        await callback.message.answer(
            "Сталася помилка. Почніть запис спочатку."
        )
        await state.clear()
        await callback.answer()
        return

    logger.info(
        "Обрана дата: %s | Service: %s | Master: %s",
        selected_date,
        service_id,
        master_id
    )

    async with async_session() as session:
        slots = await get_available_slots(
            session=session,
            master_id=master_id,
            service_id=service_id,
            target_date=selected_date
        )

    logger.info("Отримано слотів: %s", len(slots))

    if not slots:
        await callback.message.answer(
            "На жаль, на цю дату немає вільного часу.\n"
            "Оберіть іншу дату."
        )
        await callback.answer()
        return

    await state.update_data(
        target_date=selected_date.isoformat()
    )

    await state.set_state(BookingStates.choosing_time)

    await callback.message.answer(
        "Оберіть час:",
        reply_markup=get_slots_keyboard(slots)
    )

    await callback.answer()


# Вибір часу
@router.callback_query(
    BookingStates.choosing_time,
    BookingCallback.filter()
)
async def process_booking_time(
    callback: CallbackQuery,
    callback_data: BookingCallback,
    state: FSMContext
):
    if callback.message is None:
        await callback.answer()
        return

    if callback_data.action != "choose_time":
        await callback.answer()
        return

    data = await state.get_data()

    service_id = data.get("service_id")
    master_id = data.get("master_id")
    target_date_str = data.get("target_date")

    if (
        service_id is None
        or master_id is None
        or target_date_str is None
    ):
        await callback.message.answer(
            "Дані запису втрачені. Почніть запис спочатку."
        )
        await state.clear()
        await callback.answer()
        return

    try:
        selected_start = datetime.fromtimestamp(
            int(callback_data.value),
            tz=KYIV_TZ
        )
        selected_date = date.fromisoformat(target_date_str)
    except ValueError:
        await callback.answer(
            "Некоректні дані часу.",
            show_alert=True
        )
        return

    if (
        selected_start.tzinfo is None
        or selected_start.utcoffset() is None
    ):
        await callback.answer(
            "Некоректний часовий пояс.",
            show_alert=True
        )
        return

    selected_start = selected_start.astimezone(KYIV_TZ)

    if selected_start.date() != selected_date:
        await callback.answer(
            "Обраний час не відповідає даті запису.",
            show_alert=True
        )
        return

    now = datetime.now(KYIV_TZ)

    if selected_start <= now:
        await callback.answer(
            "Цей час уже минув. Оберіть інший.",
            show_alert=True
        )
        return

    async with async_session() as session:
        slots = await get_available_slots(
            session=session,
            master_id=master_id,
            service_id=service_id,
            target_date=selected_date
        )

        if selected_start not in slots:
            service = None
            master = None
        else:
            service = await get_service(session, service_id)
            master = await get_master(session, master_id)

    if selected_start not in slots:
        if slots:
            await callback.message.answer(
                "На жаль, цей час уже зайнятий.\n"
                "Оберіть інший доступний час:",
                reply_markup=get_slots_keyboard(slots)
            )
        else:
            today = datetime.now(KYIV_TZ).date()

            dates = [
                today + timedelta(days=i)
                for i in range(1, 8)
            ]

            await callback.message.answer(
                "На цю дату більше немає вільного часу.\n"
                "Оберіть іншу дату:",
                reply_markup=get_dates_keyboard(dates)
            )

            await state.set_state(BookingStates.choosing_date)

        await callback.answer()
        return

    if service is None or master is None:
        await callback.message.answer(
            "Не вдалося отримати інформацію про запис. "
            "Спробуйте почати спочатку."
        )
        await state.clear()
        await callback.answer()
        return

    await state.update_data(
        start_at=selected_start.isoformat()
    )

    await state.set_state(BookingStates.confirming)

    await callback.message.answer(
        "Перевірте деталі запису:\n\n"
        f"Послуга: {service.name}\n"
        f"Майстер: {master.name}\n"
        f"Дата: {selected_start.strftime('%d.%m.%Y')}\n"
        f"Час: {selected_start.strftime('%H:%M')}",
        reply_markup=get_confirmation_keyboard()
    )

    await callback.answer()


# Підтвердження бронювання
@router.callback_query(
    BookingStates.confirming,
    BookingCallback.filter()
)
async def process_booking_confirmation(
    callback: CallbackQuery,
    callback_data: BookingCallback,
    state: FSMContext
):
    if callback.message is None:
        await callback.answer()
        return

    if callback_data.action == "cancel":
        await state.clear()

        await callback.message.answer(
            "Запис скасовано."
        )

        await callback.answer()
        return

    if callback_data.action != "confirm":
        await callback.answer()
        return

    data = await state.get_data()

    service_id = data.get("service_id")
    master_id = data.get("master_id")
    start_at_str = data.get("start_at")

    if (
        service_id is None
        or master_id is None
        or start_at_str is None
    ):
        await state.clear()

        await callback.message.answer(
            "Дані запису втрачені. Почніть запис спочатку."
        )

        await callback.answer()
        return

    try:
        start_at = datetime.fromisoformat(start_at_str)
    except ValueError:
        await state.clear()

        await callback.message.answer(
            "Некоректні дані запису. Спробуйте ще раз."
        )

        await callback.answer()
        return

    if (
        start_at.tzinfo is None
        or start_at.utcoffset() is None
    ):
        await state.clear()

        await callback.message.answer(
            "Некоректний часовий пояс. Почніть запис спочатку."
        )

        await callback.answer()
        return

    start_at = start_at.astimezone(KYIV_TZ)

    if start_at <= datetime.now(KYIV_TZ):
        await callback.message.answer(
            "Обраний час уже минув. Почніть запис заново."
        )

        await state.clear()
        await callback.answer()
        return

    try:
        async with async_session() as session:

            # Перевіряємо доступність
            slots = await get_available_slots(
                session=session,
                master_id=master_id,
                service_id=service_id,
                target_date=start_at.date()
            )

            if start_at not in slots:
                service = None
                user = None
                booking = None
            else:
                service = await get_service(
                    session,
                    service_id
                )

                user = await get_user_by_telegram_id(
                    session=session,
                    telegram_id=callback.from_user.id
                )

                if service is not None and user is not None:
                    end_at = start_at + timedelta(
                        minutes=service.duration_minutes
                    )

                    booking = await add_booking(
                        session=session,
                        user_id=user.id,
                        master_id=master_id,
                        service_id=service_id,
                        start_at=start_at,
                        end_at=end_at
                    )

                    await session.commit()
                else:
                    booking = None

    except IntegrityError:
        await callback.message.answer(
            "Не вдалося створити запис: цей час щойно "
            "став недоступним. Спробуйте обрати інший."
        )

        await state.clear()
        await callback.answer()
        return

    except ValueError as error:
        await callback.message.answer(
            f"Не вдалося створити запис: {error}"
        )

        await state.clear()
        await callback.answer()
        return

    if start_at not in slots:
        await state.update_data(start_at=None)

        if slots:
            await state.set_state(BookingStates.choosing_time)

            await callback.message.answer(
                "Цей час уже зайнятий. Оберіть інший:",
                reply_markup=get_slots_keyboard(slots)
            )
        else:
            today = datetime.now(KYIV_TZ).date()

            dates = [
                today + timedelta(days=i)
                for i in range(1, 8)
            ]

            await state.update_data(target_date=None)
            await state.set_state(BookingStates.choosing_date)

            await callback.message.answer(
                "На цю дату більше немає вільного часу.\n"
                "Оберіть іншу дату:",
                reply_markup=get_dates_keyboard(dates)
            )

        await callback.answer()
        return

    if service is None:
        await state.clear()

        await callback.message.answer(
            "Послугу не знайдено. Почніть запис спочатку."
        )

        await callback.answer()
        return

    if user is None:
        await state.clear()

        await callback.message.answer(
            "Користувача не знайдено. Почніть запис спочатку."
        )

        await callback.answer()
        return

    await state.clear()

    await callback.message.answer(
        "✅ Ви успішно записані!\n\n"
        f"Номер запису: {booking.id}\n"
        f"Послуга: {service.name}\n"
        f"Дата: {start_at.strftime('%d.%m.%Y')}\n"
        f"Час: {start_at.strftime('%H:%M')}\n"
        f"Завершення: {end_at.strftime('%H:%M')}"
    )

    await callback.answer()
