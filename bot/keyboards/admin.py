from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup
from database.models import Master, Service


def get_admin_keyboard() -> ReplyKeyboardMarkup:

    builder = ReplyKeyboardBuilder()

    builder.button(text="📋 Переглянути записи")
    builder.button(text="💇 Керування послугами")
    builder.button(text="👨‍💼 Керування майстрами")
    builder.button(text="🕒 Робочий графік")
    builder.button(text="➕ Додати послугу")
    builder.button(text="✏️ Редагувати послугу")
    builder.button(text="➕ Додати майстра")
    builder.button(text="✏️ Редагувати майстра")
    builder.button(text="🔄 Змінити статус майстра")
    builder.button(text="⚙️ Налаштувати графік")
    builder.button(text="🗑 Видалити послугу")
    builder.button(text="🗑 Видалити майстра")

    builder.adjust(2, 2, 2, 2, 2, 2)

    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder="Оберіть адміністративну дію"
    )

def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❌ Скасувати")]
        ],
        resize_keyboard=True
    )

def get_assign_masters_keyboard(
    masters: list[Master],
    selected_ids: set[int]
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()

    for master in masters:
        selected = master.id in selected_ids

        text = (
            f"{'✅' if selected else '⬜'} {master.name}"
        )

        builder.button(
            text=text,
            callback_data=f"assign_master:{master.id}"
        )

    builder.button(
        text="💾 Підтвердити вибір",
        callback_data="assign_masters_confirm"
    )

    builder.button(
        text="❌ Скасувати",
        callback_data="assign_masters_cancel"
    )

    builder.adjust(1)

    return builder.as_markup()


def get_delete_service_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(
        text="🗑 Так, видалити назавжди",
        callback_data="delete_service_confirm"
    )

    builder.button(
        text="❌ Скасувати",
        callback_data="delete_service_cancel"
    )

    builder.adjust(1)

    return builder.as_markup()

def get_service_management_keyboard(
    services: list[Service]
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()

    for service in services:
        action = "🔴 Деактивувати" if service.is_active else "🟢 Активувати"

        builder.button(
            text=f"{service.name} — {action}",
            callback_data=f"service_status:{service.id}"
        )

    builder.adjust(1)

    return builder.as_markup()

def get_admin_bookings_keyboard(
    booking_ids: list[int]
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()

    for booking_id in booking_ids:
        builder.button(
            text=f"❌ Скасувати запис №{booking_id}",
            callback_data=f"admin_cancel_booking:{booking_id}"
        )

    builder.adjust(1)

    return builder.as_markup()


def get_admin_booking_confirmation_keyboard(
    booking_id: int
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()

    builder.button(
        text="❌ Так, скасувати запис",
        callback_data=f"admin_cancel_confirm:{booking_id}"
    )

    builder.button(
        text="↩️ Ні, повернутися",
        callback_data="admin_cancel_abort"
    )

    builder.adjust(1)

    return builder.as_markup()

def get_edit_service_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(
        text="✏️ Редагувати інформацію",
        callback_data="edit_service_info"
    )

    builder.button(
        text="👥 Змінити майстрів",
        callback_data="edit_service_masters"
    )

    builder.button(
        text="❌ Скасувати",
        callback_data="edit_service_cancel"
    )

    builder.adjust(1)

    return builder.as_markup()


def get_edit_service_masters_keyboard(
    masters: list[Master],
    selected_ids: set[int]
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()

    for master in masters:
        selected = master.id in selected_ids

        builder.button(
            text=f"{'✅' if selected else '⬜'} {master.name}",
            callback_data=f"edit_service_master:{master.id}"
        )

    builder.button(
        text="💾 Зберегти зміни",
        callback_data="edit_service_masters_save"
    )

    builder.button(
        text="❌ Скасувати",
        callback_data="edit_service_masters_cancel"
    )

    builder.adjust(1)

    return builder.as_markup()


def get_edit_service_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(
        text="✏️ Редагувати інформацію",
        callback_data="edit_service_info"
    )

    builder.button(
        text="👥 Змінити майстрів",
        callback_data="edit_service_masters"
    )

    builder.button(
        text="❌ Скасувати",
        callback_data="edit_service_cancel"
    )

    builder.adjust(1)

    return builder.as_markup()


def get_edit_service_masters_keyboard(
    masters: list[Master],
    selected_ids: set[int]
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()

    for master in masters:
        selected = master.id in selected_ids

        builder.button(
            text=f"{'✅' if selected else '⬜'} {master.name}",
            callback_data=f"edit_service_master:{master.id}"
        )

    builder.button(
        text="💾 Зберегти зміни",
        callback_data="edit_service_masters_save"
    )

    builder.button(
        text="❌ Скасувати",
        callback_data="edit_service_masters_cancel"
    )

    builder.adjust(1)

    return builder.as_markup()