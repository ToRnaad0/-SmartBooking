
from aiogram.filters.callback_data import CallbackData


class MasterCallback(CallbackData, prefix="master"):

    action: str
    master_id: int
    service_id: int
