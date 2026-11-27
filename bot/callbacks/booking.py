
from aiogram.filters.callback_data import CallbackData


class BookingCallback(CallbackData, prefix="booking"):
    action: str
    value: str
