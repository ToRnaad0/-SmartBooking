import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message

from config import settings
from database.engine import (
    async_session,
    check_db_connection,
    close_db
)
from services.user import get_or_create_user

from bot.keyboards.client import get_main_keyboard
from bot.handlers.client.services import show_services

from bot.handlers.client.booking import router as booking_router
from bot.handlers.service import router as service_router
from bot.handlers.client.my_bookings import router as my_bookings_router
from bot.handlers.admin.menu import router as admin_router
from bot.handlers.admin.bookings import router as admin_bookings_router
from bot.handlers.admin.services import router as admin_services_router
from bot.handlers.admin.masters import router as admin_masters_router
from bot.handlers.admin.schedule import router as schedule_router

from bot.handlers.admin.assing_masters import router as assign_masters_router

# Обробник команди /start
async def start_handler(message: Message):
    tg_user = message.from_user

    if tg_user is None:
        return

    # Створюємо сесію БД
    async with async_session() as session:
        try:
            # Отримуємо користувача або створюємо нового
            user = await get_or_create_user(
                session=session,
                telegram_id=tg_user.id,
                username=tg_user.username,
                first_name=tg_user.first_name,
                last_name=tg_user.last_name
            )

            # Зберігаємо зміни в БД
            await session.commit()

        except Exception:
            await session.rollback()
            logging.exception("Помилка під час реєстрації користувача")
            await message.answer(
                "Виникла помилка. Спробуйте пізніше."
            )
            return

    await message.answer(
        "Вітаємо! 👋\n"
        "Раді бачити вас у нашому салоні краси!\n\n"
        "Оберіть послугу, щоб продовжити.",
        reply_markup=get_main_keyboard()
    )




# Головна функція
async def main():
    logging.basicConfig(level=logging.INFO)

    bot = Bot(
        token=settings.BOT_TOKEN.get_secret_value()
    )

    dp = Dispatcher()

    dp.message.register(start_handler, CommandStart())

    dp.include_router(service_router)
    dp.include_router(booking_router)
    dp.include_router(my_bookings_router)
    dp.include_router(admin_router)
    dp.include_router(admin_bookings_router)
    dp.include_router(admin_services_router)
    dp.include_router(admin_masters_router)
    dp.include_router(schedule_router)
    dp.include_router(assign_masters_router)
    
    dp.message.register(
        show_services,
        F.text == "💇 Наші послуги"
    )

    try:
        # Перевіряємо підключення до БД
        if not await check_db_connection():
            raise RuntimeError("Не вдалося підключитися до БД")

        logging.info("Підключення до БД успішне")

        # Запускаємо бота
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types()
        )

    finally:
        # Закриваємо ресурси
        try:
            await bot.session.close()
        finally:
            await close_db()
    


if __name__ == "__main__":
    asyncio.run(main())