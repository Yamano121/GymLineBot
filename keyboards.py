# app/keyboards.py

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import date, timedelta

def get_main_menu(is_admin: bool = False) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(text="Расписание занятий", callback_data="schedule"),
            InlineKeyboardButton(text="Мои записи", callback_data="my_bookings"),
        ],
        [
            InlineKeyboardButton(text="Купить абонемент", callback_data="buy_membership"),
            InlineKeyboardButton(text="Профиль", callback_data="profile"),
        ],
        [
            InlineKeyboardButton(text="О клубе", callback_data="about_club"),
            InlineKeyboardButton(text="Помощь", callback_data="help"),
        ]
    ]
    if is_admin:
        buttons.append([InlineKeyboardButton(text="Админ: Добавить занятие", callback_data="admin_add_schedule")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_date_keyboard() -> InlineKeyboardMarkup:
    today = date.today()
    buttons = []
    row = []
    for i in range(7):
        current = today + timedelta(days=i)
        day_str = current.strftime("%d %b")
        weekday = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][current.weekday()]
        text = f"{day_str} ({weekday})"
        if i == 0:
            text = f"Сегодня ({weekday})"
        row.append(InlineKeyboardButton(text=text, callback_data=f"date_{current.isoformat()}"))
        if len(row) == 3:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="🔙 Назад в меню", callback_data="back_to_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_schedule_keyboard(schedules):
    buttons = []
    for sched, class_name, trainer_name, room_name, free_slots in schedules:
        time_str = sched.date_time.strftime("%H:%M")
        status = "мест нет" if free_slots <= 0 else f"свободно: {free_slots}"
        button_text = f"{time_str} — {class_name} ({trainer_name}, {room_name}) — {status}"
        if free_slots <= 0:
            buttons.append([InlineKeyboardButton(text=button_text, callback_data="full")])
        else:
            buttons.append([InlineKeyboardButton(
                text=f"Записаться: {button_text}",
                callback_data=f"book_{sched.id}"
            )])
    buttons.append([InlineKeyboardButton(text="🔙 Назад к датам", callback_data="schedule")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_bookings_keyboard(bookings):
    buttons = []
    for booking in bookings:
        booking_obj = booking[0]
        dt = booking[1]
        class_name = booking[2]
        time_str = dt.strftime("%d.%m %H:%M")
        button_text = f"❌ Отменить: {time_str} — {class_name}"
        buttons.append([InlineKeyboardButton(text=button_text, callback_data=f"cancel_booking_{booking_obj.id}")])
    buttons.append([InlineKeyboardButton(text="🔙 Назад в меню", callback_data="back_to_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)