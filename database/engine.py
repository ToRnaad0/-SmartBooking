from sqlalchemy import text

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
)

from config import settings


# Створення асинхронного Engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
)


# Фабрика асинхронних сесій
async_session = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
)



async def check_db_connection():
    async with engine.connect() as connection:
        result = await connection.execute(text("SELECT 1"))
        return result.scalar_one() == 1

# Закриття підключення до БД
async def close_db():
    await engine.dispose()