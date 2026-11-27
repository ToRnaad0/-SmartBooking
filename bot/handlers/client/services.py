import logging

from aiogram.types import Message
from sqlalchemy.exc import SQLAlchemyError

from database.engine import async_session
from services.service import get_catalog
from bot.keyboards.services import get_services_keyboard


logger = logging.getLogger(__name__)


async def show_services(message: Message):
    try:
        async with async_session() as session:
            services = await get_catalog(session)

        if not services:
            await message.answer(
                "На жаль, зараз немає доступних послуг."
            )
            return

        text = "💇 Наші послуги\n\n"

        for index, service in enumerate(services, start=1):
            price = f"{service.price.normalize():f}"

            text += (
                f"{index}. {service.name}\n"
                f"💰 {price} грн\n"
                f"⏱ {service.duration_minutes} хв\n\n"
            )

        await message.answer(
            text,
            reply_markup=get_services_keyboard(services)
        )

    except SQLAlchemyError:
        logger.exception("Помилка під час отримання каталогу послуг")

        await message.answer(
            "⚠️ Не вдалося завантажити каталог послуг. "
            "Спробуйте пізніше."
        )