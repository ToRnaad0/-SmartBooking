
from html import escape
from zoneinfo import ZoneInfo

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy.exc import SQLAlchemyError

from database.engine import async_session

from bot.filters.admin import AdminFilter, AdminCallbackFilter

from aiogram.exceptions import TelegramAPIError

from bot.keyboards.admin import (
    get_admin_bookings_keyboard,
    get_admin_booking_confirmation_keyboard
)

from services.booking import (
    get_bookings_with_details,
    get_booking,
    cancel_admin_booking
)


router = Router()

KYIV_TZ = ZoneInfo("Europe/Kyiv")


# ==========================================
# Формування списку бронювань
# ==========================================

def format_bookings(
    bookings: list,
    success_message: str | None = None
) -> tuple[str, list[int]]:

    if not bookings:
        text = "📭 Активних бронювань поки немає."

        if success_message:
            text = f"{success_message}\n\n{text}"

        return text, []

    text = ["📋 <b>Список бронювань:</b>\n"]
    booking_ids = []

    if success_message:
        text.insert(0, f"{success_message}\n")

    for booking, user, service, master in bookings[:10]:

        client_name = user.first_name or "Клієнт"

        if user.last_name:
            client_name += f" {user.last_name}"

        start_at = booking.start_at.astimezone(KYIV_TZ)
        end_at = booking.end_at.astimezone(KYIV_TZ)

        text.append(
            f"📋 <b>Запис №{booking.id}</b>\n\n"
            f"👤 Клієнт: {escape(client_name)}\n"
            f"💇 Послуга: {escape(service.name)}\n"
            f"👨‍💼 Майстер: {escape(master.name)}\n"
            f"📅 Дата: {start_at:%d.%m.%Y}\n"
            f"🕒 Час: {start_at:%H:%M}–{end_at:%H:%M}\n"
        )

        booking_ids.append(booking.id)

    return "\n".join(text), booking_ids


# ==========================================
# Оновлення списку бронювань
# ==========================================

async def update_bookings_message(
    message: Message,
    success_message: str | None = None
):

    try:
        async with async_session() as session:
            bookings = await get_bookings_with_details(
                session=session
            )

    except SQLAlchemyError:
        await message.edit_text(
            "❌ Не вдалося оновити список бронювань."
        )
        return

    text, booking_ids = format_bookings(
        bookings=bookings,
        success_message=success_message
    )

    keyboard = (
        get_admin_bookings_keyboard(booking_ids)
        if booking_ids else None
    )

    await message.edit_text(
        text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# ==========================================
# Перегляд усіх активних бронювань
# ==========================================

@router.message(
    F.text == "📋 Переглянути записи",
    AdminFilter()
)
async def show_all_bookings(message: Message):

    try:
        async with async_session() as session:
            bookings = await get_bookings_with_details(
                session=session
            )

    except SQLAlchemyError:
        await message.answer(
            "❌ Не вдалося отримати список бронювань. Спробуйте пізніше."
        )
        return

    text, booking_ids = format_bookings(bookings)

    keyboard = (
        get_admin_bookings_keyboard(booking_ids)
        if booking_ids else None
    )

    await message.answer(
        text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# ==========================================
# Вибір бронювання для скасування
# ==========================================

@router.callback_query(
    F.data.startswith("admin_cancel_booking:"),
    AdminCallbackFilter()
)
async def start_admin_booking_cancellation(
    callback: CallbackQuery
):

    try:
        booking_id = int(callback.data.split(":")[-1])

        async with async_session() as session:
            booking = await get_booking(
                session=session,
                booking_id=booking_id
            )

    except (ValueError, AttributeError):
        await callback.answer(
            "❌ Некоректний ID бронювання.",
            show_alert=True
        )
        return

    except SQLAlchemyError:
        await callback.answer(
            "❌ Не вдалося отримати бронювання.",
            show_alert=True
        )
        return

    if booking is None:
        await callback.answer(
            "❌ Бронювання не знайдено.",
            show_alert=True
        )
        return

    if booking.status != "confirmed":
        await callback.answer(
            "Це бронювання вже неактивне.",
            show_alert=True
        )
        return

    await callback.message.edit_text(
        f"⚠️ <b>Підтвердження скасування</b>\n\n"
        f"Ви впевнені, що хочете скасувати запис №{booking_id}?\n\n"
        "Після підтвердження цей час знову стане доступним для бронювання.",
        reply_markup=get_admin_booking_confirmation_keyboard(
            booking_id
        ),
        parse_mode="HTML"
    )

    await callback.answer()


# ==========================================
# Підтвердження скасування
# ==========================================


@router.callback_query(
    F.data.startswith("admin_cancel_confirm:"),
    AdminCallbackFilter()
)
async def confirm_admin_booking_cancellation(callback: CallbackQuery):
    try:
        booking_id = int(callback.data.split(":")[-1])

        async with async_session() as session:
            booking, user, service, master = await cancel_admin_booking(
                session=session,
                booking_id=booking_id
            )

            await session.commit()

    except (ValueError, AttributeError) as error:
        await callback.answer(
            str(error) if str(error) else "Некоректний ID бронювання.",
            show_alert=True
        )
        return

    except SQLAlchemyError:
        await callback.answer(
            "❌ Не вдалося скасувати бронювання.",
            show_alert=True
        )
        return

    # Повідомляємо клієнта після успішного commit
    start_at = booking.start_at.astimezone(KYIV_TZ)
    end_at = booking.end_at.astimezone(KYIV_TZ)

    notification_text = (
        "❌ <b>Ваш запис скасовано адміністрацією</b>\n\n"
        f"📋 Запис №{booking.id}\n"
        f"💇 Послуга: {escape(service.name)}\n"
        f"👨‍💼 Майстер: {escape(master.name)}\n"
        f"📅 Дата: {start_at:%d.%m.%Y}\n"
        f"🕒 Час: {start_at:%H:%M}–{end_at:%H:%M}\n\n"
        "На жаль, адміністрація була змушена скасувати ваш запис.\n"
        "Ви можете записатися повторно, обравши інший зручний час. "
        "Перепрошуємо за незручності 🙏"
    )

    notification_sent = True

    try:
        await callback.bot.send_message(
            chat_id=user.telegram_id,
            text=notification_text,
            parse_mode="HTML"
        )
    except TelegramAPIError:
        notification_sent = False

    if notification_sent:
        await callback.answer("Запис скасовано!")
    else:
        await callback.answer(
            "Запис скасовано, але клієнту не вдалося надіслати повідомлення.",
            show_alert=True
        )

    await update_bookings_message(
        message=callback.message,
        success_message=f"✅ Запис №{booking.id} успішно скасовано."
    )



# ==========================================
# Скасування операції адміністратором
# ==========================================

@router.callback_query(
    F.data == "admin_cancel_abort",
    AdminCallbackFilter()
)
async def abort_admin_booking_cancellation(
    callback: CallbackQuery
):

    await callback.answer("Скасування операції.")

    await update_bookings_message(
        message=callback.message
    )
