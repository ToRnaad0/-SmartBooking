"""add confirmed booking master constraint

Revision ID: 47c69007c245
Revises: a41d4617830e
Create Date: 2026-11-21 15:20:50.532813

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '47c69007c245'
down_revision: Union[str, Sequence[str], None] = 'a41d4617830e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "check_confirmed_booking_master",
        "bookings",
        "status != 'confirmed' OR master_id IS NOT NULL"
    )


def downgrade() -> None:
    op.drop_constraint(
        "check_confirmed_booking_master",
        "bookings",
        type_="check"
    )