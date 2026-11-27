import logging

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

from sqlalchemy.exc import SQLAlchemyError

from database.engine import async_session
from database.repositories import get_user_by_telegram_id

from services.booking import (
    get_upcoming_user_bookings,
    cancel_user_booking
)

from bot.callbacks.booking import BookingCallback
from bot.keyboards.booking import get_user_bookings_keyboard


router = Router()

logger = logging.getLogger(__name__)


# Формування тексту списку бронювань
def format_bookings(bookings) -> str:

    text = "📅 **Ваші записи:**\n\n"

    for booking in bookings:
        text += (
            f"🆔 Бронювання №{booking.id}\n"
            f"🕒 Початок: {booking.start_at:%d.%m.%Y %H:%M}\n"
            f"🕒 Завершення: {booking.end_at:%d.%m.%Y %H:%M}\n\n"
        )

    return text


# Показати записи користувача
@router.message(F.text == "📅 Мої записи")
async def show_my_bookings(message: Message):

    try:
        async with async_session() as session:

            user = await get_user_by_telegram_id(
                session,
                message.from_user.id
            )

            if user is None:
                await message.answer("Не вдалося знайти ваш профіль.")
                return

            bookings = await get_upcoming_user_bookings(
                session=session,
                user_id=user.id
            )

            if not bookings:
                await message.answer(
                    "📅 У вас поки немає майбутніх записів."
                )
                return

            await message.answer(
                format_bookings(bookings),
                parse_mode="Markdown",
                reply_markup=get_user_bookings_keyboard(bookings)
            )

    except SQLAlchemyError:
        logger.exception("Database error while fetching user bookings")

        await message.answer(
            "⚠️ Не вдалося завантажити ваші записи. Спробуйте пізніше."
        )


# Скасувати бронювання
@router.callback_query(
    BookingCallback.filter(F.action == "cancel_booking")
)
async def cancel_booking_handler(
    callback: CallbackQuery,
    callback_data: BookingCallback
):

    # 1. Перетворюємо зовнішні дані на int
    try:
        booking_id = int(callback_data.value)
    except ValueError:
        await callback.answer(
            "Некоректний ID бронювання.",
            show_alert=True
        )
        return

    try:
        async with async_session() as session:

            # 2. Знаходимо користувача
            user = await get_user_by_telegram_id(
                session,
                callback.from_user.id
            )

            if user is None:
                await callback.answer(
                    "Не вдалося знайти ваш профіль.",
                    show_alert=True
                )
                return

            # 3. Виконуємо бізнес-логіку скасування
            try:
                await cancel_user_booking(
                    session=session,
                    booking_id=booking_id,
                    user_id=user.id
                )

            except ValueError as error:
                await callback.answer(
                    str(error),
                    show_alert=True
                )
                return

            # 4. Зберігаємо зміни
            await session.commit()

            # 5. Повторно отримуємо актуальний список
            bookings = await get_upcoming_user_bookings(
                session=session,
                user_id=user.id
            )

            # 6. Оновлюємо повідомлення
            if callback.message:
                if not bookings:
                    await callback.message.edit_text(
                        "📅 У вас поки немає майбутніх записів.",
                        reply_markup=None
                    )
                else:
                    await callback.message.edit_text(
                        format_bookings(bookings),
                        parse_mode="Markdown",
                        reply_markup=get_user_bookings_keyboard(bookings)
                    )

            await callback.answer("Запис успішно скасовано!")

    except SQLAlchemyError:
        logger.exception("Database error while cancelling booking")

        # Відкочуємо незбережені зміни
        # Якщо транзакція вже закрита, rollback безпечний
        try:
            await session.rollback()
        except Exception:
            logger.exception("Rollback failed")

        await callback.answer(
            "⚠️ Помилка бази даних. Спробуйте пізніше.",
            show_alert=True
        )