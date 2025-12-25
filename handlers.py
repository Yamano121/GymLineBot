# app/handlers.py
import aiogram
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from datetime import date

from app.database.request import (
    set_user,
    get_schedules_by_date,
    book_on_schedule,
    get_user_bookings,
    cancel_booking
)
from app.keyboards import (
    get_main_menu,
    get_date_keyboard,
    get_schedule_keyboard,
    get_bookings_keyboard
)

router = Router()

# ==================== /start ====================
@router.message(Command("start"))
async def start_handler(message: Message):
    user = await set_user(
        tg_id=message.from_user.id,
        name=message.from_user.full_name or "Дорогой гость"
    )

    welcome_text = (
        f"Привет, <b>{user.name}</b>! 👋\n\n"
        "Добро пожаловать в <b>GymLine Fitness Club</b> 💪\n\n"
        "Выбери, что хочешь сделать сегодня:"
    )

    await message.answer(
        text=welcome_text,
        reply_markup=get_main_menu(),
        parse_mode="HTML"
    )

# ==================== Главный обработчик всех callback ====================
@router.callback_query(lambda c: True)
async def global_callback_handler(callback: CallbackQuery):
    data = callback.data

    try:
        # ---------- Запись на занятие ----------
        if data.startswith("book_"):
            schedule_id = int(data.split("_")[1])
            result = await book_on_schedule(callback.from_user.id, schedule_id)
            await callback.answer(result, show_alert=True)
            # Возвращаемся к выбору даты после записи
            await callback.message.edit_text(
                text="<b>Выбери день для просмотра расписания:</b>",
                reply_markup=get_date_keyboard(),
                parse_mode="HTML"
            )
            return

        # ---------- Отмена записи ----------
        if data.startswith("cancel_booking_"):
            booking_id = int(data.split("_")[-1])
            success = await cancel_booking(callback.from_user.id, booking_id)
            await callback.answer(
                "✅ Запись отменена!" if success else "❌ Не удалось отменить",
                show_alert=True
            )
            # Обновляем "Мои записи"
            await global_callback_handler(callback)
            return

        # ---------- Выбор даты для расписания ----------
        if data.startswith("date_"):
            selected_date = date.fromisoformat(data[5:])
            schedules = await get_schedules_by_date(selected_date)

            day_str = selected_date.strftime("%d %B %Y (%A)")
            if not schedules:
                text = f"<b>Расписание на {day_str}</b>\n\nЗанятий нет 😌\nВыбери другой день"
                keyboard = get_date_keyboard()
            else:
                lines = [f"<b>Расписание на {day_str}</b>\n"]
                for s in schedules:
                    sched, class_name, trainer, room, free = s
                    time_str = sched.date_time.strftime("%H:%M")
                    status = "мест нет 😔" if free <= 0 else f"свободно: {free} ✅"
                    lines.append(f"⏰ <b>{time_str}</b> — {class_name}\n")
                    lines.append(f"   👨‍🏫 {trainer} | 📍 {room}\n")
                    lines.append(f"   {status}\n")
                text = "\n".join(lines)
                keyboard = get_schedule_keyboard(schedules)

            await callback.message.edit_text(
                text=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            await callback.answer()
            return

        # ---------- Кнопка "Расписание занятий" ----------
        if data == "schedule":
            text = "<b>Выбери день для просмотра расписания:</b>"
            keyboard = get_date_keyboard()
            await callback.message.edit_text(
                text=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            await callback.answer()
            return

        # ---------- Мои записи ----------
        if data == "my_bookings":
            bookings = await get_user_bookings(callback.from_user.id)

            if not bookings:
                text = "<b>Твои записи</b>\n\nУ тебя пока нет активных записей 😌\nПерейди в расписание и выбери занятие!"
                keyboard = get_main_menu()
            else:
                lines = ["<b>Твои записи на занятия:</b>\n"]
                for b in bookings:
                    booking, dt, class_name, trainer, room, _ = b
                    dt_str = dt.strftime("%d.%m.%Y %H:%M")
                    lines.append(f"📅 <b>{dt_str}</b>\n")
                    lines.append(f"   💪 {class_name}\n")
                    lines.append(f"   👨‍🏫 {trainer} | 📍 {room}\n\n")
                text = "\n".join(lines)
                keyboard = get_bookings_keyboard(bookings)

            await callback.message.edit_text(
                text=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            await callback.answer()
            return

        # ---------- Возврат в главное меню ----------
        if data == "back_to_main":
            text = "Главное меню. Выбери действие:"
            keyboard = get_main_menu()
            await callback.message.edit_text(
                text=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            await callback.answer()
            return

        # ---------- Статичные разделы ----------
        texts = {
            "buy_membership": (
                "<b>Абонементы</b>\n\n"
                "• Месячный — 5 000 ₽\n"
                "• Годовой — 45 000 ₽ (скидка 25%)\n\n"
                "Оплата онлайн — скоро будет доступна!"
            ),
            "profile": (
                f"<b>Твой профиль</b>\n\n"
                f"Имя: {callback.from_user.full_name}\n"
                f"Telegram ID: {callback.from_user.id}\n"
                f"Статус: Член клуба 🏅"
            ),
            "about_club": (
                "<b>GymLine Fitness Club</b>\n\n"
                "Современный фитнес-клуб в центре города\n\n"
                "• 3 комфортных зала\n"
                "• Новейшее оборудование\n"
                "• Групповые занятия каждый день\n"
                "• Опытные тренеры\n"
                "• Душевые, сауна, парковка\n\n"
                "Мы работаем для твоего здоровья и настроения! ❤️"
            ),
            "help": (
                "<b>Помощь</b>\n\n"
                "• «Расписание занятий» → выбери день → запишись\n"
                "• «Мои записи» → отмена брони\n"
                "• Абонемент даёт доступ ко всем занятиям\n\n"
                "Вопросы? Пиши @gymline_support"
            )
        }

        if data in texts:
            text = texts[data]
            keyboard = get_main_menu()
            await callback.message.edit_text(
                text=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            await callback.answer()
            return

    except aiogram.exceptions.TelegramBadRequest as e:
        if "message is not modified" in str(e).lower():
            await callback.answer()
            return
        raise

    await callback.answer()