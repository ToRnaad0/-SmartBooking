
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder


def get_main_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()

    builder.add(
        KeyboardButton(text="💇 Наші послуги"),
        KeyboardButton(text="📅 Мої записи")
    )

    builder.adjust(1)

    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder="Оберіть дію"
    )
