
from datetime import date, datetime

from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup

from bot.callbacks.booking import BookingCallback

from database.models import Booking


# Клавіатура вибору дати
def get_dates_keyboard(dates: list[date]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for target_date in dates:
        builder.button(
            text=target_date.strftime("%d.%m"),
            callback_data=BookingCallback(
                action="choose_date",
                value=target_date.isoformat()
            )
        )

    builder.adjust(3)

    return builder.as_markup()


# Клавіатура вибору часу
def get_slots_keyboard(slots: list[datetime]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    for slot in slots:
        builder.button(
            text=slot.strftime("%H:%M"),
            callback_data=BookingCallback(
                action="choose_time",
                value=str(int(slot.timestamp()))
            )
        )

    builder.adjust(3)

    return builder.as_markup()


def get_confirmation_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(
        text="✅ Підтвердити запис",
        callback_data=BookingCallback(
            action="confirm",
            value="yes"
        )
    )

    builder.button(
        text="❌ Скасувати",
        callback_data=BookingCallback(
            action="cancel",
            value="no"
        )
    )

    builder.adjust(1)

    return builder.as_markup()

# Клавіатура керування майбутніми бронюваннями користувача
def get_user_bookings_keyboard(
    bookings: list[Booking]
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()

    for booking in bookings:
        builder.button(
            text=f"❌ Скасувати запис №{booking.id}",
            callback_data=BookingCallback(
                action="cancel_booking",
                value=str(booking.id)
            )
        )

    builder.adjust(1)

    return builder.as_markup()