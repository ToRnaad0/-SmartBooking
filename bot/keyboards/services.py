
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup

from database.models import Service
from bot.callbacks.service import ServiceCallback


def get_services_keyboard(
    services: list[Service]
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()

    for service in services:

        builder.button(
            text=service.name,
            callback_data=ServiceCallback(
                action="select",
                service_id=service.id
            )
        )

    # Одна кнопка в кожному рядку
    builder.adjust(1)

    return builder.as_markup()
