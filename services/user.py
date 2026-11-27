
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User
from database.repositories import (
    get_user_by_telegram_id,
    create_user
)


async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    username: str | None,
    first_name: str,
    last_name: str | None
) -> User:

    user = await get_user_by_telegram_id(
        session=session,
        telegram_id=telegram_id
    )

    if user is not None:
        return user

    user = await create_user(
        session=session,
        telegram_id=telegram_id,
        username=username,
        first_name=first_name,
        last_name=last_name
    )

    return user
