
from aiogram.filters import BaseFilter
from aiogram.types import Message, CallbackQuery

from config.settings import settings


class AdminFilter(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        return (
            message.from_user is not None
            and message.from_user.id in settings.ADMIN_IDS
        )


class AdminCallbackFilter(BaseFilter):
    async def __call__(self, callback: CallbackQuery) -> bool:
        return (
            callback.from_user is not None
            and callback.from_user.id in settings.ADMIN_IDS
        )
