"""
Handlers for the Exams section.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.inline import (
    courses_list_keyboard, priority_keyboard, confirm_keyboard,
    exams_list_keyboard, exam_actions_keyboard, exam_edit_field_keyboard,
    jalali_year_keyboard, jalali_month_keyboard, jalali_day_keyboard,
)
from app.keyboards.reply import exams_menu_keyboard, cancel_keyboard
from app.services.course_service import CourseService
from app.services.exam_service import ExamService
from app.states.states import AddExamStates, EditExamStates, DeleteExamStates

router = Router(name="exams")

DATE_PREFIX = "exam"


# ── Cancel ────────────────────────────────────────────────────────────────────

@router.message(F.text == "❌ انصراف")
async def cancel_any(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("عملیات لغو شد.", reply_markup=exams_menu_keyboard())


# ── View All Exams ────────────────────────────────────────────────────────────

@router.message(F.text == "📋 مشاهده امتحانات")
async def view_exams(message: Message, session: AsyncSession) -> None:
    svc = ExamService(session)
    exams = await svc.list_exams(message.from_user.id)
    if not exams:
        await message.answer("هیچ امتحانی ثبت نشده است.")
        return
    await message.answer(
        "امتحانی را برای مشاهده جزئیات انتخاب کنید:",
        reply_markup=exams_list_keyboard(exams, "view_exam"),
    )


@router.callback_query(F.data.startswith("view_exam:"))
async def view_exam_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    exam_id = int(callback.data.split(":")[1])
    svc = ExamService(session)
    exam = await svc.get_exam(callback.from_user.id, exam_id)
    if not exam:
        await callback.answer("❌ امتحان یافت نشد.", show_alert=True)
        return
    text = svc.format_exam(exam)
    await callback.message.edit_text(
        text,
        reply_markup=exam_actions_keyboard(exam_id),
        parse_mode="Markdown",
    )
    await callback.answer()


# ── Add Exam ──────────────────────────────────────────────────────────────────

@router.message(F.text == "➕ افزودن امتحان")
async def add_exam_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    svc = CourseService(session)
    courses = await svc.list_courses(message.from_user.id)
    if not courses:
        await message.answer("⚠️ ابتدا باید حداقل یک درس ثبت کنید.")
        return
    await state.set_state(AddExamStates.select_course)
    await message.answer(
        "📚 امتحان برای کدام درس است؟",
        reply_markup=courses_list_keyboard(courses, "exam_course"),
    )


@router.callback_query(AddExamStates.select_course, F.data.startswith("exam_course:"))
async def add_exam_course(callback: CallbackQuery, state: FSMContext) -> None:
    course_id = int(callback.data.split(":")[1])
    await state.update_data(exam_course_id=course_id)
    await state.set_state(AddExamStates.select_priority)
    await callback.message.edit_text(
        "🎯 اولویت امتحان را انتخاب کنید:",
        reply_markup=priority_keyboard("exam_priority"),
    )
    await callback.answer()


@router.callback_query(AddExamStates.select_priority, F.data.startswith("exam_priority:"))
async def add_exam_priority(callback: CallbackQuery, state: FSMContext) -> None:
    priority = callback.data.split(":")[1]
    await state.update_data(exam_priority=priority)
    await state.set_state(AddExamStates.enter_year)
    await callback.message.edit_text(
        "📅 سال امتحان را انتخاب کنید:",
        reply_markup=jalali_year_keyboard(DATE_PREFIX),
    )
    await callback.answer()


@router.callback_query(AddExamStates.enter_year, F.data.startswith(f"{DATE_PREFIX}_year:"))
async def add_exam_year(callback: CallbackQuery, state: FSMContext) -> None:
    year = int(callback.data.split(":")[1])
    await state.update_data(exam_year=year)
    await state.set_state(AddExamStates.enter_month)
    await callback.message.edit_text(
        "📅 ماه را انتخاب کنید:",
        reply_markup=jalali_month_keyboard(DATE_PREFIX, year),
    )
    await callback.answer()


@router.callback_query(AddExamStates.enter_month, F.data.startswith(f"{DATE_PREFIX}_month:"))
async def add_exam_month(callback: CallbackQuery, state: FSMContext) -> None:
    parts = callback.data.split(":")
    year = int(parts[1])
    month = int(parts[2])
    await state.update_data(exam_month=month)
    await state.set_state(AddExamStates.enter_day)
    await callback.message.edit_text(
        "📅 روز را انتخاب کنید:",
        reply_markup=jalali_day_keyboard(DATE_PREFIX, year, month),
    )
    await callback.answer()


@router.callback_query(AddExamStates.enter_day, F.data.startswith(f"{DATE_PREFIX}_day:"))
async def add_exam_day(callback: CallbackQuery, state: FSMContext) -> None:
    parts = callback.data.split(":")
    year = int(parts[1])
    month = int(parts[2])
    day = int(parts[3])
    await state.update_data(exam_day=day)
    await state.set_state(AddExamStates.enter_time)
    await callback.message.edit_text(
        f"📅 تاریخ: {year}/{month:02d}/{day:02d}\n\n"
        "⏰ ساعت امتحان را وارد کنید (مثال: 09:00)\n"
        "یا «ندارم» بنویسید برای رد کردن:"
    )
    await callback.answer()


@router.message(AddExamStates.enter_time)
async def add_exam_time(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    exam_time = None if text.lower() in ("ندارم", "-", "") else text
    await state.update_data(exam_time=exam_time)
    await state.set_state(AddExamStates.enter_location)
    await message.answer(
        "📍 مکان امتحان را وارد کنید:\n(یا «ندارم» برای رد کردن)"
    )


@router.message(AddExamStates.enter_location)
async def add_exam_location(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    location = None if text.lower() in ("ندارم", "-", "") else text
    await state.update_data(exam_location=location)
    await state.set_state(AddExamStates.enter_description)
    await message.answer(
        "📝 توضیحات امتحان را وارد کنید:\n(یا «ندارم» برای رد کردن)"
    )


@router.message(AddExamStates.enter_description)
async def add_exam_description(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    text = (message.text or "").strip()
    description = None if text.lower() in ("ندارم", "-", "") else text

    data = await state.get_data()
    svc = ExamService(session)
    exam, err = await svc.add_exam(
        user_id=message.from_user.id,
        course_id=data["exam_course_id"],
        priority=data["exam_priority"],
        jalali_year=data["exam_year"],
        jalali_month=data["exam_month"],
        jalali_day=data["exam_day"],
        exam_time=data.get("exam_time"),
        location=data.get("exam_location"),
        description=description,
    )
    await state.clear()
    if err:
        await message.answer(err, reply_markup=exams_menu_keyboard())
    else:
        await message.answer(
            f"✅ امتحان با موفقیت ثبت شد!\n\n{svc.format_exam(exam)}",
            reply_markup=exams_menu_keyboard(),
            parse_mode="Markdown",
        )


# ── Edit Exam ─────────────────────────────────────────────────────────────────

@router.message(F.text == "✏️ ویرایش امتحان")
async def edit_exam_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    svc = ExamService(session)
    exams = await svc.list_exams(message.from_user.id)
    if not exams:
        await message.answer("هیچ امتحانی برای ویرایش وجود ندارد.")
        return
    await state.set_state(EditExamStates.select_exam)
    await message.answer(
        "امتحانی که می‌خواهید ویرایش کنید را انتخاب کنید:",
        reply_markup=exams_list_keyboard(exams, "select_edit_exam"),
    )


@router.callback_query(EditExamStates.select_exam, F.data.startswith("select_edit_exam:"))
async def edit_exam_select(callback: CallbackQuery, state: FSMContext) -> None:
    exam_id = int(callback.data.split(":")[1])
    await state.update_data(edit_exam_id=exam_id)
    await state.set_state(EditExamStates.select_field)
    await callback.message.edit_text(
        "کدام فیلد را ویرایش می‌کنید؟",
        reply_markup=exam_edit_field_keyboard(exam_id),
    )
    await callback.answer()


@router.callback_query(
    EditExamStates.select_field, F.data.startswith("exam_edit_field:")
)
async def edit_exam_field(callback: CallbackQuery, state: FSMContext) -> None:
    parts = callback.data.split(":")
    field = parts[1]
    exam_id = int(parts[2])
    await state.update_data(edit_exam_field=field, edit_exam_id=exam_id)
    await state.set_state(EditExamStates.enter_new_value)

    prompts = {
        "time": "⏰ ساعت جدید را وارد کنید (مثال: 10:30):",
        "location": "📍 مکان جدید را وارد کنید:",
        "desc": "📝 توضیحات جدید را وارد کنید:",
    }
    if field in prompts:
        await callback.message.edit_text(prompts[field])
    elif field == "date":
        await state.set_state(AddExamStates.enter_year)
        await state.update_data(is_edit=True)
        await callback.message.edit_text(
            "📅 سال جدید را انتخاب کنید:",
            reply_markup=jalali_year_keyboard(DATE_PREFIX),
        )
    elif field == "priority":
        await callback.message.edit_text(
            "🎯 اولویت جدید را انتخاب کنید:",
            reply_markup=priority_keyboard("exam_edit_priority"),
        )
    await callback.answer()


@router.message(EditExamStates.enter_new_value)
async def edit_exam_new_value(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    data = await state.get_data()
    exam_id = data["edit_exam_id"]
    field = data["edit_exam_field"]
    svc = ExamService(session)
    value = (message.text or "").strip()

    if field == "time":
        exam, err = await svc.edit_time(message.from_user.id, exam_id, value)
    elif field == "location":
        exam, err = await svc.edit_location(message.from_user.id, exam_id, value)
    elif field == "desc":
        exam, err = await svc.edit_description(message.from_user.id, exam_id, value)
    else:
        exam, err = None, "❌ عملیات نامعتبر."

    await state.clear()
    if err:
        await message.answer(err, reply_markup=exams_menu_keyboard())
    else:
        await message.answer(
            f"✅ امتحان بروزرسانی شد!\n\n{svc.format_exam(exam)}",
            reply_markup=exams_menu_keyboard(),
            parse_mode="Markdown",
        )


@router.callback_query(F.data.startswith("exam_edit_priority:"))
async def edit_exam_priority_select(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    priority = callback.data.split(":")[1]
    data = await state.get_data()
    exam_id = data.get("edit_exam_id")
    svc = ExamService(session)
    exam, err = await svc.edit_priority(callback.from_user.id, exam_id, priority)
    await state.clear()
    if err:
        await callback.message.edit_text(err)
    else:
        await callback.message.edit_text(
            f"✅ اولویت بروزرسانی شد!\n\n{svc.format_exam(exam)}",
            parse_mode="Markdown",
        )
    await callback.answer()


# ── Delete Exam ───────────────────────────────────────────────────────────────

@router.message(F.text == "🗑 حذف امتحان")
async def delete_exam_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    svc = ExamService(session)
    exams = await svc.list_exams(message.from_user.id)
    if not exams:
        await message.answer("هیچ امتحانی برای حذف وجود ندارد.")
        return
    await state.set_state(DeleteExamStates.confirm)
    await message.answer(
        "امتحانی که می‌خواهید حذف کنید را انتخاب کنید:",
        reply_markup=exams_list_keyboard(exams, "confirm_del_exam"),
    )


@router.callback_query(DeleteExamStates.confirm, F.data.startswith("confirm_del_exam:"))
async def delete_exam_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    exam_id = int(callback.data.split(":")[1])
    await state.update_data(del_exam_id=exam_id)
    await callback.message.edit_text(
        "⚠️ آیا مطمئن هستید که می‌خواهید این امتحان را حذف کنید؟",
        reply_markup=confirm_keyboard("do_del_exam:yes", "do_del_exam:no"),
    )
    await callback.answer()


@router.callback_query(F.data == "do_del_exam:yes")
async def delete_exam_yes(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    exam_id = data.get("del_exam_id")
    await state.clear()
    svc = ExamService(session)
    ok, err = await svc.delete_exam(callback.from_user.id, exam_id)
    if ok:
        await callback.message.edit_text("✅ امتحان با موفقیت حذف شد.")
    else:
        await callback.message.edit_text(err)
    await callback.answer()


@router.callback_query(F.data == "do_del_exam:no")
async def delete_exam_no(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("❌ عملیات حذف لغو شد.")
    await callback.answer()


# ── Actions from detail view ──────────────────────────────────────────────────

@router.callback_query(F.data.startswith("exam_edit:"))
async def exam_edit_from_detail(callback: CallbackQuery, state: FSMContext) -> None:
    exam_id = int(callback.data.split(":")[1])
    await state.update_data(edit_exam_id=exam_id)
    await state.set_state(EditExamStates.select_field)
    await callback.message.edit_text(
        "کدام فیلد را ویرایش می‌کنید؟",
        reply_markup=exam_edit_field_keyboard(exam_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("exam_delete:"))
async def exam_delete_from_detail(callback: CallbackQuery, state: FSMContext) -> None:
    exam_id = int(callback.data.split(":")[1])
    await state.update_data(del_exam_id=exam_id)
    await state.set_state(DeleteExamStates.confirm)
    await callback.message.edit_text(
        "⚠️ آیا مطمئن هستید که می‌خواهید این امتحان را حذف کنید؟",
        reply_markup=confirm_keyboard("do_del_exam:yes", "do_del_exam:no"),
    )
    await callback.answer()
