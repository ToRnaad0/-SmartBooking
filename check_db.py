
import asyncio
from sqlalchemy import text
from database.engine import engine


async def main():
    async with engine.connect() as connection:

        queries = {
            "CONNECTION": """
                SELECT
                    current_database(),
                    current_user,
                    current_schema(),
                    current_setting('search_path'),
                    inet_server_addr()::text,
                    inet_server_port()
            """,

            "BOOKINGS TABLES": """
                SELECT
                    schemaname,
                    tablename,
                    tableowner
                FROM pg_tables
                WHERE tablename = 'bookings'
            """,

            "ALEMBIC TABLES": """
                SELECT
                    schemaname,
                    tablename
                FROM pg_tables
                WHERE tablename = 'alembic_version'
            """,

            "BOOKINGS COLUMNS": """
                SELECT
                    table_schema,
                    column_name,
                    is_nullable
                FROM information_schema.columns
                WHERE table_name = 'bookings'
                ORDER BY table_schema, ordinal_position
            """,

            "BOOKINGS CONSTRAINTS": """
                SELECT
                    conname,
                    pg_get_constraintdef(oid)
                FROM pg_constraint
                WHERE conrelid = 'public.bookings'::regclass
            """,

            "ALEMBIC VERSION": """
                SELECT * FROM public.alembic_version
            """
        }

        for title, query in queries.items():
            print(f"\n{'=' * 15} {title} {'=' * 15}")

            result = await connection.execute(text(query))

            for row in result.mappings():
                print(dict(row))

    await engine.dispose()


print("DATABASE HOST:", engine.url.host)
print("DATABASE NAME:", engine.url.database)
print("DATABASE USER:", engine.url.username)

asyncio.run(main())
