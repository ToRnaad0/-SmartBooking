from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.filters.admin import AdminFilter
from bot.keyboards.admin import get_admin_keyboard


router = Router()


@router.message(
    Command("admin"),
    AdminFilter()
)
async def admin_menu(message: Message):

    await message.answer(
        "🔐 **Панель адміністратора**\n\n"
        "Вітаємо в адміністративній панелі SmartBooking!\n"
        "Оберіть потрібний розділ:",
        reply_markup=get_admin_keyboard(),
        parse_mode="Markdown"
    )