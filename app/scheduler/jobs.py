"""
APScheduler configuration and scheduled job definitions.

Jobs:
    - daily_schedule_broadcast: Every day at 07:00 Tehran time.
    - homework_reminders: Every hour, checks for upcoming homework.
    - exam_reminders: Every hour, checks for upcoming exams.
"""
from __future__ import annotations

import logging
from datetime import timedelta, datetime

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.config import config
from app.utils.constants import (
    DAILY_MESSAGE_HOUR, DAILY_MESSAGE_MINUTE,
    HOMEWORK_REMINDER_OFFSETS_HOURS, EXAM_REMINDER_OFFSETS_HOURS,
)

logger = logging.getLogger(__name__)

TEHRAN_TZ = pytz.timezone("Asia/Tehran")

# Module-level bot reference set at startup
_bot = None
_session_factory = None


def init_scheduler(bot, session_factory) -> AsyncIOScheduler:
    """
    Create and return a configured scheduler.

    Args:
        bot: Aiogram Bot instance.
        session_factory: SQLAlchemy async_sessionmaker.
    """
    global _bot, _session_factory
    _bot = bot
    _session_factory = session_factory

    scheduler = AsyncIOScheduler(timezone=TEHRAN_TZ)

    # Daily schedule broadcast at 07:00 Tehran
    scheduler.add_job(
        daily_schedule_broadcast,
        CronTrigger(
            hour=DAILY_MESSAGE_HOUR,
            minute=DAILY_MESSAGE_MINUTE,
            timezone=TEHRAN_TZ,
        ),
        id="daily_broadcast",
        name="Daily schedule broadcast",
        replace_existing=True,
    )

    # Homework reminders – check every hour
    scheduler.add_job(
        homework_reminders,
        IntervalTrigger(hours=1),
        id="homework_reminders",
        name="Homework reminders",
        replace_existing=True,
    )

    # Exam reminders – check every hour
    scheduler.add_job(
        exam_reminders,
        IntervalTrigger(hours=1),
        id="exam_reminders",
        name="Exam reminders",
        replace_existing=True,
    )

    return scheduler


# ── Job implementations ───────────────────────────────────────────────────────

async def daily_schedule_broadcast() -> None:
    """
    Send each active user their today's class schedule at 07:00 Tehran time.
    """
    if _bot is None or _session_factory is None:
        return

    logger.info("Running daily_schedule_broadcast job")

    async with _session_factory() as session:
        from app.database.repositories.user_repo import UserRepository
        from app.services.schedule_service import ScheduleService

        user_repo = UserRepository(session)
        user_ids = await user_repo.get_all_active_ids()

        svc = ScheduleService(session)
        for user_id in user_ids:
            try:
                day_name, slots = await svc.get_today_schedule(user_id)
                if not day_name:
                    text = "📅 امروز تعطیل است. روز خوبی داشته باشید! 🌟"
                else:
                    active = [s for s in slots if s.course_id is not None]
                    if not active:
                        text = "📅 امروز کلاسی ندارید. روز خوبی داشته باشید! 🌟"
                    else:
                        text = (
                            f"🌅 *صبح بخیر!*\n\n"
                            + svc.format_schedule_text(day_name, active)
                        )

                await _bot.send_message(
                    chat_id=user_id,
                    text=text,
                    parse_mode="Markdown",
                )
            except Exception as exc:
                logger.warning("Failed to send daily message to %s: %s", user_id, exc)

        await session.commit()


async def homework_reminders() -> None:
    """
    Check for homework due in 1d, 12h, or 3h and send reminders.
    """
    if _bot is None or _session_factory is None:
        return

    now = datetime.now(TEHRAN_TZ)
    logger.info("Running homework_reminders job at %s", now.isoformat())

    async with _session_factory() as session:
        from app.database.repositories.homework_repo import HomeworkRepository
        from app.database.repositories.settings_repo import ReminderLogRepository
        from app.utils.jalali import format_jalali
        from app.utils.constants import PRIORITY_EMOJI, PRIORITY_DISPLAY

        hw_repo = HomeworkRepository(session)
        log_repo = ReminderLogRepository(session)

        for offset_hours in HOMEWORK_REMINDER_OFFSETS_HOURS:
            target_dt = now + timedelta(hours=offset_hours)
            target_date = target_dt.date()

            homeworks = await hw_repo.get_upcoming_for_reminder(target_date)

            for hw in homeworks:
                already = await log_repo.already_sent(
                    hw.user_id, "homework", hw.id, offset_hours
                )
                if already:
                    continue

                priority_icon = PRIORITY_EMOJI.get(hw.priority, "")
                course_name = hw.course.name if hw.course else "نامشخص"
                date_str = format_jalali(hw.due_date)

                if offset_hours == 24:
                    time_label = "فردا"
                elif offset_hours == 12:
                    time_label = "۱۲ ساعت دیگر"
                else:
                    time_label = "۳ ساعت دیگر"

                text = (
                    f"⏰ *یادآوری تکلیف*\n\n"
                    f"📚 {course_name}\n"
                    f"{priority_icon} {PRIORITY_DISPLAY.get(hw.priority, '')}\n"
                    f"📅 {date_str}\n"
                    f"📝 {hw.description}\n\n"
                    f"🔔 تحویل: *{time_label}*"
                )

                try:
                    await _bot.send_message(
                        chat_id=hw.user_id,
                        text=text,
                        parse_mode="Markdown",
                    )
                    await log_repo.log(hw.user_id, "homework", hw.id, offset_hours)
                except Exception as exc:
                    logger.warning(
                        "Failed to send homework reminder to %s: %s", hw.user_id, exc
                    )

        await session.commit()


async def exam_reminders() -> None:
    """
    Check for exams due in 7d, 3d, 1d, or 3h and send reminders.
    """
    if _bot is None or _session_factory is None:
        return

    now = datetime.now(TEHRAN_TZ)
    logger.info("Running exam_reminders job at %s", now.isoformat())

    async with _session_factory() as session:
        from app.database.repositories.exam_repo import ExamRepository
        from app.database.repositories.settings_repo import ReminderLogRepository
        from app.utils.jalali import format_jalali
        from app.utils.constants import PRIORITY_EMOJI, PRIORITY_DISPLAY

        exam_repo = ExamRepository(session)
        log_repo = ReminderLogRepository(session)

        for offset_hours in EXAM_REMINDER_OFFSETS_HOURS:
            target_dt = now + timedelta(hours=offset_hours)
            target_date = target_dt.date()

            exams = await exam_repo.get_on_date(target_date)

            for exam in exams:
                already = await log_repo.already_sent(
                    exam.user_id, "exam", exam.id, offset_hours
                )
                if already:
                    continue

                priority_icon = PRIORITY_EMOJI.get(exam.priority, "")
                course_name = exam.course.name if exam.course else "نامشخص"
                date_str = format_jalali(exam.exam_date)

                days = offset_hours // 24
                if days >= 1:
                    time_label = f"{days} روز دیگر"
                else:
                    time_label = f"{offset_hours} ساعت دیگر"

                time_str = f"\n⏰ ساعت: {exam.exam_time}" if exam.exam_time else ""
                loc_str = f"\n📍 مکان: {exam.location}" if exam.location else ""

                text = (
                    f"⏰ *یادآوری امتحان*\n\n"
                    f"📖 {course_name}\n"
                    f"{priority_icon} {PRIORITY_DISPLAY.get(exam.priority, '')}\n"
                    f"📅 {date_str}{time_str}{loc_str}\n\n"
                    f"🔔 امتحان: *{time_label}*"
                )

                try:
                    await _bot.send_message(
                        chat_id=exam.user_id,
                        text=text,
                        parse_mode="Markdown",
                    )
                    await log_repo.log(exam.user_id, "exam", exam.id, offset_hours)
                except Exception as exc:
                    logger.warning(
                        "Failed to send exam reminder to %s: %s", exam.user_id, exc
                    )

        await session.commit()
