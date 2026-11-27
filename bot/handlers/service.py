
from aiogram import Router, F
from aiogram.types import CallbackQuery

from database.engine import async_session

from bot.callbacks.service import ServiceCallback

from services.service import get_service
from services.master import get_masters_for_service

from bot.keyboards.masters import get_masters_keyboard

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram.fsm.context import FSMContext

from bot.callbacks.master import MasterCallback
from bot.states.booking import BookingStates
from bot.keyboards.booking import get_dates_keyboard

router = Router()


@router.callback_query(
    ServiceCallback.filter(F.action == "select")
)
async def select_service_handler(
    callback: CallbackQuery,
    callback_data: ServiceCallback
):

    async with async_session() as session:

        # 1. Отримуємо послугу за ID
        service = await get_service(
            session=session,
            service_id=callback_data.service_id
        )

        # 2. Перевіряємо існування та активність
        if service is None or not service.is_active:

            await callback.answer(
                "Ця послуга недоступна",
                show_alert=True
            )
            return

        # 3. Отримуємо майстрів для послуги
        masters = await get_masters_for_service(
            session=session,
            service_id=service.id
        )

    # 4. Перевіряємо наявність майстрів
    if not masters:

        await callback.message.edit_text(
            f"На жаль, зараз немає майстрів "
            f"для послуги «{service.name}»."
        )

        await callback.answer()
        return

    # 5. Формуємо список майстрів
    await callback.message.edit_text(
        f"Ви обрали послугу: {service.name}\n\n"
        f"Оберіть майстра:",
        reply_markup=get_masters_keyboard(
            masters=masters,
            service_id=service.id
        )
    )

    await callback.answer()


KYIV_TZ = ZoneInfo("Europe/Kyiv")


@router.callback_query(
    MasterCallback.filter(F.action == "select")
)
async def select_master_handler(
    callback: CallbackQuery,
    callback_data: MasterCallback,
    state: FSMContext
):
    if callback.message is None:
        await callback.answer()
        return

    # 1. Отримуємо майстрів, які надають обрану послугу
    async with async_session() as session:
        masters = await get_masters_for_service(
            session=session,
            service_id=callback_data.service_id
        )

        # 2. Перевіряємо, чи майстер справді доступний для послуги
        selected_master = next(
            (
                master for master in masters
                if master.id == callback_data.master_id
            ),
            None
        )

    if selected_master is None:
        await callback.answer(
            "Цей майстер недоступний для обраної послуги.",
            show_alert=True
        )
        return

    # 3. Зберігаємо вибір у FSM
    await state.update_data(
        service_id=callback_data.service_id,
        master_id=callback_data.master_id
    )

    # 4. Формуємо список дат на найближчі 7 днів
    today = datetime.now(KYIV_TZ).date()

    dates = [
        today + timedelta(days=i)
        for i in range(7)
    ]

    # 5. Переходимо до вибору дати
    await state.set_state(BookingStates.choosing_date)

    # 6. Показуємо календар
    await callback.message.edit_text(
        f"Ви обрали майстра: {selected_master.name}\n\n"
        "Оберіть дату запису:",
        reply_markup=get_dates_keyboard(dates)
    )

    await callback.answer()

