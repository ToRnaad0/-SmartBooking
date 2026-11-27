
"""preserve booking history and prevent overlaps

Revision ID: a41d4617830e
Revises: b98bf0bd57a3
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a41d4617830e"
down_revision: Union[str, Sequence[str], None] = "b98bf0bd57a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Додаємо історичні поля як nullable
    op.add_column(
        "bookings",
        sa.Column("master_name", sa.String(128), nullable=True)
    )

    op.add_column(
        "bookings",
        sa.Column("service_name", sa.String(128), nullable=True)
    )

    op.add_column(
        "bookings",
        sa.Column("service_price", sa.Numeric(10, 2), nullable=True)
    )

    # 2. Заповнюємо історичні дані для старих бронювань
    op.execute("""
        UPDATE bookings b
        SET master_name = m.name
        FROM masters m
        WHERE b.master_id = m.id
    """)

    op.execute("""
        UPDATE bookings b
        SET
            service_name = s.name,
            service_price = s.price
        FROM services s
        WHERE b.service_id = s.id
    """)

    # 3. Робимо історичні поля обов'язковими
    op.alter_column(
        "bookings",
        "master_name",
        existing_type=sa.String(128),
        nullable=False
    )

    op.alter_column(
        "bookings",
        "service_name",
        existing_type=sa.String(128),
        nullable=False
    )

    op.alter_column(
        "bookings",
        "service_price",
        existing_type=sa.Numeric(10, 2),
        nullable=False
    )

    # 4. Видаляємо старі зовнішні ключі
    op.drop_constraint(
        "bookings_master_id_fkey",
        "bookings",
        type_="foreignkey"
    )

    op.drop_constraint(
        "bookings_service_id_fkey",
        "bookings",
        type_="foreignkey"
    )

    # 5. Дозволяємо NULL після видалення майстра або послуги
    op.alter_column(
        "bookings",
        "master_id",
        existing_type=sa.Integer(),
        nullable=True
    )

    op.alter_column(
        "bookings",
        "service_id",
        existing_type=sa.Integer(),
        nullable=True
    )

    # 6. Створюємо нові FK з ON DELETE SET NULL
    op.create_foreign_key(
        "bookings_master_id_fkey",
        "bookings",
        "masters",
        ["master_id"],
        ["id"],
        ondelete="SET NULL"
    )

    op.create_foreign_key(
        "bookings_service_id_fkey",
        "bookings",
        "services",
        ["service_id"],
        ["id"],
        ondelete="SET NULL"
    )

    # 7. Додаємо захист від подвійного бронювання
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")

    op.execute("""
        ALTER TABLE bookings
        ADD CONSTRAINT exclude_overlapping_master_bookings
        EXCLUDE USING gist (
            master_id WITH =,
            tstzrange(start_at, end_at, '[)') WITH &&
        )
        WHERE (status = 'confirmed')
    """)


def downgrade() -> None:
    # Не можна безпечно повернути стару схему,
    # якщо після upgrade майстрів або послуги вже видалили.
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM bookings
                WHERE master_id IS NULL
                   OR service_id IS NULL
            ) THEN
                RAISE EXCEPTION
                    'Cannot downgrade: bookings contain NULL master_id or service_id';
            END IF;
        END
        $$;
    """)

    op.drop_constraint(
        "exclude_overlapping_master_bookings",
        "bookings",
        type_="exclude"
    )

    op.drop_constraint(
        "bookings_master_id_fkey",
        "bookings",
        type_="foreignkey"
    )

    op.drop_constraint(
        "bookings_service_id_fkey",
        "bookings",
        type_="foreignkey"
    )

    op.alter_column(
        "bookings",
        "master_id",
        existing_type=sa.Integer(),
        nullable=False
    )

    op.alter_column(
        "bookings",
        "service_id",
        existing_type=sa.Integer(),
        nullable=False
    )

    op.create_foreign_key(
        "bookings_master_id_fkey",
        "bookings",
        "masters",
        ["master_id"],
        ["id"]
    )

    op.create_foreign_key(
        "bookings_service_id_fkey",
        "bookings",
        "services",
        ["service_id"],
        ["id"]
    )

    op.drop_column("bookings", "service_price")
    op.drop_column("bookings", "service_name")
    op.drop_column("bookings", "master_name")
