from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date, datetime, timedelta

from app.database.models import User, Schedule, Booking, ClassType, Trainer, Room
from app.database.models import async_session  # фабрика сессий

async def set_user(tg_id: int, name: str = "Не указано", phone: str = "Не указано"):
    """
    Создаёт пользователя, если его нет, или возвращает существующего
    """
    async with async_session() as session:
        result = await session.execute(select(User).where(User.telegram_id == tg_id))
        user = result.scalar_one_or_none()

        if user is None:
            user = User(
                telegram_id=tg_id,
                name=name,
                phone=phone
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)

        return user

async def get_schedules_by_date(target_date: date):
    """
    Возвращает расписание на конкретную дату с количеством свободных мест
    """
    start = datetime.combine(target_date, datetime.min.time())
    end = start + timedelta(days=1)

    async with async_session() as session:
        subquery = (
            select(Booking.schedule_id, func.count().label('booked_count'))
            .where(Booking.status == "confirmed")
            .group_by(Booking.schedule_id)
            .subquery()
        )

        result = await session.execute(
            select(
                Schedule, ClassType.name, Trainer.name, Room.name,
                (Schedule.max_slots - func.coalesce(subquery.c.booked_count, 0)).label('free_slots')
            )
            .join(ClassType, Schedule.class_type_id == ClassType.id)
            .join(Trainer, Schedule.trainer_id == Trainer.id)
            .join(Room, Schedule.room_id == Room.id)
            .outerjoin(subquery, Schedule.id == subquery.c.schedule_id)
            .where(Schedule.date_time >= start)
            .where(Schedule.date_time < end)
            .order_by(Schedule.date_time)
        )
        return result.all()

async def book_on_schedule(tg_id: int, schedule_id: int) -> str:
    """
    Записывает пользователя на занятие
    Возвращает сообщение об успехе или ошибке
    """
    async with async_session() as session:
        # Находим пользователя
        user_result = await session.execute(select(User).where(User.telegram_id == tg_id))
        user = user_result.scalar_one_or_none()
        if not user:
            return "Ошибка: пользователь не найден. Напиши /start"

        # Находим занятие
        schedule_result = await session.execute(select(Schedule).where(Schedule.id == schedule_id))
        schedule = schedule_result.scalar_one_or_none()
        if not schedule:
            return "Занятие не найдено"

        # Считаем количество записей
        booked_count = await session.scalar(
            select(func.count(Booking.id))
            .where(Booking.schedule_id == schedule_id)
            .where(Booking.status == "confirmed")
        )

        if booked_count >= schedule.max_slots:
            return "К сожалению, все места заняты 😔"

        # Проверяем, не записан ли уже
        already = await session.scalar(
            select(1)
            .where(Booking.schedule_id == schedule_id)
            .where(Booking.user_id == user.id)
            .where(Booking.status == "confirmed")
        )
        if already:
            return "Ты уже записан на это занятие!"

        # Создаём запись
        booking = Booking(schedule_id=schedule_id, user_id=user.id, status="confirmed")
        session.add(booking)
        await session.commit()

        return "✅ Ты успешно записан на занятие!"

async def get_user_bookings(tg_id: int):
    """
    Возвращает список записей пользователя с деталями
    """
    async with async_session() as session:
        result = await session.execute(
            select(Booking, Schedule.date_time, ClassType.name, Trainer.name, Room.name, Schedule.max_slots)
            .join(Schedule, Booking.schedule_id == Schedule.id)
            .join(ClassType, Schedule.class_type_id == ClassType.id)
            .join(Trainer, Schedule.trainer_id == Trainer.id)
            .join(Room, Schedule.room_id == Room.id)
            .join(User, Booking.user_id == User.id)
            .where(User.telegram_id == tg_id)
            .where(Booking.status == "confirmed")
            .order_by(Schedule.date_time)
        )
        return result.all()

async def cancel_booking(tg_id: int, booking_id: int) -> bool:
    """
    Отменяет запись пользователя
    Возвращает True если успешно
    """
    async with async_session() as session:
        result = await session.execute(
            select(Booking)
            .join(User, Booking.user_id == User.id)
            .where(User.telegram_id == tg_id)
            .where(Booking.id == booking_id)
            .where(Booking.status == "confirmed")
        )
        booking = result.scalar_one_or_none()

        if booking:
            booking.status = "cancelled"
            await session.commit()
            return True
        return False