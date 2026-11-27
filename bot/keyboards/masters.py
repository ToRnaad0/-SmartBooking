
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup

from database.models import Master
from bot.callbacks.master import MasterCallback


def get_masters_keyboard(
    masters: list[Master],
    service_id: int
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()

    for master in masters:

        builder.button(
            text=master.name,
            callback_data=MasterCallback(
                action="select",
                master_id=master.id,
                service_id=service_id
            )
        )

    # Одна кнопка в кожному рядку
    builder.adjust(1)

    return builder.as_markup()
