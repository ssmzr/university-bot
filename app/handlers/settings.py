"""
Handlers for the Settings section.
"""
from __future__ import annotations

import io

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.inline import confirm_keyboard
from app.keyboards.reply import settings_menu_keyboard, main_menu_keyboard, cancel_keyboard
from app.database.repositories.settings_repo import SettingsRepository
from app.services.user_service import ExportImportService, UserService
from app.states.states import SettingsStates

router = Router(name="settings")


# ── Cancel ────────────────────────────────────────────────────────────────────

@router.message(F.text == "❌ انصراف")
async def cancel_any(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("عملیات لغو شد.", reply_markup=settings_menu_keyboard())


# ── Timezone ──────────────────────────────────────────────────────────────────

@router.message(F.text == "🌐 تغییر منطقه زمانی")
async def change_timezone_start(message: Message, state: FSMContext) -> None:
    await state.set_state(SettingsStates.change_timezone)
    await message.answer(
        "🌐 منطقه زمانی فعلی: *Asia/Tehran*\n\n"
        "منطقه زمانی جدید را وارد کنید:\n"
        "مثال: Asia/Tehran | Europe/London | UTC",
        reply_markup=cancel_keyboard(),
        parse_mode="Markdown",
    )


@router.message(SettingsStates.change_timezone)
async def change_timezone_done(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    tz = (message.text or "").strip()
    # Basic validation
    import pytz
    if tz not in pytz.all_timezones:
        await message.answer(
            "❌ منطقه زمانی نامعتبر است.\n"
            "لطفاً یک منطقه زمانی معتبر وارد کنید. مثال: Asia/Tehran"
        )
        return

    repo = SettingsRepository(session)
    settings = await repo.get_or_create_for_user(message.from_user.id)
    settings.timezone = tz
    await session.flush()

    await state.clear()
    await message.answer(
        f"✅ منطقه زمانی به *{tz}* تغییر یافت.",
        reply_markup=settings_menu_keyboard(),
        parse_mode="Markdown",
    )


# ── Default Reminder Time ─────────────────────────────────────────────────────

@router.message(F.text == "⏰ زمان یادآوری پیش‌فرض")
async def change_reminder_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    repo = SettingsRepository(session)
    settings = await repo.get_or_create_for_user(message.from_user.id)
    await state.set_state(SettingsStates.change_reminder_time)
    await message.answer(
        f"⏰ زمان یادآوری پیش‌فرض فعلی: *{settings.reminder_time} دقیقه قبل*\n\n"
        "زمان جدید را به دقیقه وارد کنید:\n"
        "مثال: 30 | 60 | 120",
        reply_markup=cancel_keyboard(),
        parse_mode="Markdown",
    )


@router.message(SettingsStates.change_reminder_time)
async def change_reminder_done(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    text = (message.text or "").strip()
    if not text.isdigit() or int(text) <= 0:
        await message.answer("❌ لطفاً یک عدد مثبت وارد کنید.")
        return

    minutes = int(text)
    repo = SettingsRepository(session)
    settings = await repo.get_or_create_for_user(message.from_user.id)
    settings.reminder_time = minutes
    await session.flush()

    await state.clear()
    await message.answer(
        f"✅ زمان یادآوری به *{minutes} دقیقه* تغییر یافت.",
        reply_markup=settings_menu_keyboard(),
        parse_mode="Markdown",
    )


# ── Export Data ───────────────────────────────────────────────────────────────

@router.message(F.text == "📤 خروجی داده‌ها")
async def export_data(message: Message, session: AsyncSession) -> None:
    svc = ExportImportService(session)
    json_str = await svc.export_data(message.from_user.id)

    file_bytes = json_str.encode("utf-8")
    doc = BufferedInputFile(file_bytes, filename="university_data.json")

    await message.answer_document(
        doc,
        caption="✅ داده‌های شما با موفقیت خروجی گرفته شد.",
    )


# ── Import Data ───────────────────────────────────────────────────────────────

@router.message(F.text == "📥 ورودی داده‌ها")
async def import_data_info(message: Message) -> None:
    await message.answer(
        "📥 برای وارد کردن داده‌ها، فایل JSON که قبلاً خروجی گرفتید را ارسال کنید.\n\n"
        "⚠️ توجه: این عملیات داده‌های موجود را بازنویسی نمی‌کند، بلکه اضافه می‌کند."
    )


@router.message(F.document)
async def receive_import_file(message: Message, session: AsyncSession) -> None:
    """Handle JSON file upload for data import."""
    if not message.document.file_name.endswith(".json"):
        await message.answer("❌ فقط فایل‌های JSON پشتیبانی می‌شوند.")
        return

    import json
    from app.services.course_service import CourseService
    from app.services.homework_service import HomeworkService
    from app.services.exam_service import ExamService
    from app.utils.jalali import parse_jalali_string

    bot = message.bot
    file = await bot.get_file(message.document.file_id)
    file_bytes = await bot.download_file(file.file_path)
    content = file_bytes.read().decode("utf-8")

    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        await message.answer("❌ فایل JSON نامعتبر است.")
        return

    user_id = message.from_user.id
    course_svc = CourseService(session)
    hw_svc = HomeworkService(session)
    exam_svc = ExamService(session)

    imported_courses: dict[str, int] = {}
    course_errors = 0
    for c in data.get("courses", []):
        course, err = await course_svc.add_course(user_id, c["name"], int(c["units"]))
        if course:
            imported_courses[c["name"]] = course.id
        else:
            # Course may already exist
            existing = await course_svc.repo.get_by_name(user_id, c["name"])
            if existing:
                imported_courses[c["name"]] = existing.id
            else:
                course_errors += 1

    hw_count = 0
    for h in data.get("homeworks", []):
        course_id = imported_courses.get(h.get("course", ""))
        if not course_id:
            continue
        due = parse_jalali_string(h.get("due_date", ""))
        if not due:
            continue
        import jdatetime
        jd = jdatetime.date.fromgregorian(date=due)
        hw, _ = await hw_svc.add_homework(
            user_id, course_id,
            h.get("priority", "medium"),
            jd.year, jd.month, jd.day,
            h.get("description", ""),
        )
        if hw:
            hw_count += 1

    exam_count = 0
    for e in data.get("exams", []):
        course_id = imported_courses.get(e.get("course", ""))
        if not course_id:
            continue
        ed = parse_jalali_string(e.get("exam_date", ""))
        if not ed:
            continue
        import jdatetime
        jd = jdatetime.date.fromgregorian(date=ed)
        exam, _ = await exam_svc.add_exam(
            user_id, course_id,
            e.get("priority", "high"),
            jd.year, jd.month, jd.day,
            e.get("exam_time"),
            e.get("location"),
            e.get("description"),
        )
        if exam:
            exam_count += 1

    await message.answer(
        f"✅ ورودی داده‌ها کامل شد:\n\n"
        f"📚 دروس وارد شده: {len(imported_courses)}\n"
        f"📝 تکالیف وارد شده: {hw_count}\n"
        f"📖 امتحانات وارد شده: {exam_count}"
    )


# ── Delete All Data ───────────────────────────────────────────────────────────

@router.message(F.text == "🗑 حذف همه داده‌ها")
async def delete_all_start(message: Message, state: FSMContext) -> None:
    await state.set_state(SettingsStates.confirm_delete_all)
    await message.answer(
        "⚠️ *هشدار!*\n\n"
        "این عملیات *تمام* دروس، تکالیف، امتحانات و برنامه هفتگی شما را حذف می‌کند.\n"
        "این عملیات *غیرقابل بازگشت* است!\n\n"
        "آیا مطمئن هستید؟",
        reply_markup=confirm_keyboard("do_del_all:yes", "do_del_all:no"),
        parse_mode="Markdown",
    )


@router.callback_query(F.data == "do_del_all:yes")
async def delete_all_yes(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    await state.clear()
    user_id = callback.from_user.id

    # Delete via cascade by removing all child records
    from app.database.repositories.schedule_repo import ScheduleRepository
    from app.database.repositories.homework_repo import HomeworkRepository
    from app.database.repositories.exam_repo import ExamRepository
    from app.database.repositories.course_repo import CourseRepository
    from sqlalchemy import delete
    from app.database.models.homework import Homework
    from app.database.models.exam import Exam
    from app.database.models.schedule import Schedule
    from app.database.models.course import Course
    from app.database.models.reminder_log import ReminderLog

    await session.execute(delete(ReminderLog).where(ReminderLog.user_id == user_id))
    await session.execute(delete(Homework).where(Homework.user_id == user_id))
    await session.execute(delete(Exam).where(Exam.user_id == user_id))
    await session.execute(delete(Schedule).where(Schedule.user_id == user_id))
    await session.execute(delete(Course).where(Course.user_id == user_id))
    await session.flush()

    await callback.message.edit_text(
        "✅ تمام داده‌های شما با موفقیت حذف شدند."
    )
    await callback.answer()


@router.callback_query(F.data == "do_del_all:no")
async def delete_all_no(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("❌ عملیات حذف لغو شد.")
    await callback.answer()
