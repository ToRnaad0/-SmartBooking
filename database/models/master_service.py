
from sqlalchemy import Table, Column, ForeignKey

from database.base import Base


master_services = Table(
    "master_services",
    Base.metadata,

    Column(
        "master_id",
        ForeignKey("masters.id", ondelete="CASCADE"),
        primary_key=True
    ),

    Column(
        "service_id",
        ForeignKey("services.id", ondelete="CASCADE"),
        primary_key=True
    )
)
