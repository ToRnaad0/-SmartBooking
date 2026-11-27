
import pytest

from datetime import date, datetime, time
from zoneinfo import ZoneInfo
from unittest.mock import AsyncMock, patch

from services.availability import get_available_slots


KYIV_TZ = ZoneInfo("Europe/Kyiv")


@pytest.mark.asyncio
async def test_get_available_slots_without_bookings():

    target_date = date(2026, 11, 18)

    # Створюємо фейкового майстра
    master = type("Master", (), {
        "id": 1,
        "is_active": True
    })()

    # Створюємо фейкову послугу
    service = type("Service", (), {
        "id": 1,
        "is_active": True,
        "duration_minutes": 60
    })()

    # Робочий графік майстра
    schedule = type("Schedule", (), {
        "start_time": time(9, 0),
        "end_time": time(12, 0),
        "is_day_off": False
    })()

    session = AsyncMock()

    with (
        patch("services.availability.get_master", new_callable=AsyncMock) as mock_master,
        patch("services.availability.get_service", new_callable=AsyncMock) as mock_service,
        patch("services.availability.get_masters_for_service", new_callable=AsyncMock) as mock_masters,
        patch("services.availability.get_schedule_for_day", new_callable=AsyncMock) as mock_schedule,
        patch("services.availability.get_master_bookings", new_callable=AsyncMock) as mock_bookings,
        patch("services.availability.datetime") as mock_datetime
    ):

        mock_master.return_value = master
        mock_service.return_value = service
        mock_masters.return_value = [master]
        mock_schedule.return_value = schedule
        mock_bookings.return_value = []

        # Поточний час раніший за початок роботи
        mock_datetime.now.return_value = datetime(
            2026, 11, 18, 8, 0, tzinfo=KYIV_TZ
        )

        mock_datetime.combine = datetime.combine

        result = await get_available_slots(
            session=session,
            master_id=1,
            service_id=1,
            target_date=target_date
        )

    expected = [
        datetime(2026, 11, 18, 9, 0, tzinfo=KYIV_TZ),
        datetime(2026, 11, 18, 9, 30, tzinfo=KYIV_TZ),
        datetime(2026, 11, 18, 10, 0, tzinfo=KYIV_TZ),
        datetime(2026, 11, 18, 10, 30, tzinfo=KYIV_TZ),
        datetime(2026, 11, 18, 11, 0, tzinfo=KYIV_TZ)
    ]

    assert result == expected
