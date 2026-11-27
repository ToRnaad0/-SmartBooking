
from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext

from sqlalchemy.exc import SQLAlchemyError

from database.engine import async_session

from bot.filters.admin import AdminCallbackFilter
from bot.states.admin import AdminAssignMastersStates
from bot.keyboards.admin import (
    get_assign_masters_keyboard,
    get_admin_keyboard
)

from services.master import get_masters, assign_masters


router = Router()


# ==========================================
# Вибір або скасування вибору майстра
# ==========================================

@router.callback_query(
    AdminAssignMastersStates.choosing_masters,
    F.data.startswith("assign_master:"),
    AdminCallbackFilter()
)
async def toggle_master_selection(
    callback: CallbackQuery,
    state: FSMContext
):
    try:
        master_id = int(callback.data.split(":")[1])

        if master_id <= 0:
            raise ValueError

    except (ValueError, AttributeError, IndexError):
        await callback.answer(
            "❌ Некоректний ID майстра.",
            show_alert=True
        )
        return

    data = await state.get_data()

    selected_ids = set(data.get("selected_master_ids", []))

    try:
        async with async_session() as session:
            masters = await get_masters(session)

    except SQLAlchemyError:
        await callback.answer(
            "❌ Не вдалося отримати список майстрів.",
            show_alert=True
        )
        return

    active_master_ids = {master.id for master in masters}

    if master_id not in active_master_ids:
        await callback.answer(
            "❌ Цей майстер більше недоступний.",
            show_alert=True
        )
        return

    if master_id in selected_ids:
        selected_ids.remove(master_id)
    else:
        selected_ids.add(master_id)

    await state.update_data(
        selected_master_ids=list(selected_ids)
    )

    await callback.message.edit_reply_markup(
        reply_markup=get_assign_masters_keyboard(
            masters=masters,
            selected_ids=selected_ids
        )
    )

    await callback.answer()


# ==========================================
# Підтвердження вибору майстрів
# ==========================================

@router.callback_query(
    AdminAssignMastersStates.choosing_masters,
    F.data == "assign_masters_confirm",
    AdminCallbackFilter()
)
async def confirm_master_selection(
    callback: CallbackQuery,
    state: FSMContext
):
    data = await state.get_data()

    service_id = data.get("service_id")
    selected_ids = data.get("selected_master_ids", [])

    if not selected_ids:
        await callback.answer(
            "❌ Оберіть хоча б одного майстра.",
            show_alert=True
        )
        return

    try:
        async with async_session() as session:
            await assign_masters(
                session=session,
                service_id=service_id,
                master_ids=selected_ids
            )

            await session.commit()

    except ValueError as error:
        await callback.answer(
            str(error),
            show_alert=True
        )
        return

    except SQLAlchemyError:
        await callback.answer(
            "❌ Помилка бази даних. Не вдалося зберегти прив'язки.",
            show_alert=True
        )
        return

    await state.clear()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "✅ Майстрів успішно прив'язано до послуги!\n\n"
        f"👥 Кількість майстрів: {len(selected_ids)}",
        reply_markup=get_admin_keyboard()
    )

    await callback.answer("Вибір збережено!")


# ==========================================
# Скасування прив'язки майстрів
# ==========================================

@router.callback_query(
    AdminAssignMastersStates.choosing_masters,
    F.data == "assign_masters_cancel",
    AdminCallbackFilter()
)
async def cancel_master_selection(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.clear()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "❌ Прив'язку майстрів скасовано.\n\n"
        "Послугу створено, але вона поки не має прив'язаних майстрів.",
        reply_markup=get_admin_keyboard()
    )

    await callback.answer("Операцію скасовано.")
