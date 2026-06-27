"""
Handlers for the Homework section.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.inline import (
    courses_list_keyboard, priority_keyboard, confirm_keyboard,
    homeworks_list_keyboard, homework_actions_keyboard,
    homework_edit_field_keyboard, jalali_year_keyboard,
    jalali_month_keyboard, jalali_day_keyboard,
)
from app.keyboards.reply import homework_menu_keyboard, cancel_keyboard
from app.services.course_service import CourseService
from app.services.homework_service import HomeworkService
from app.states.states import AddHomeworkStates, EditHomeworkStates, DeleteHomeworkStates

router = Router(name="homework")

DATE_PREFIX = "hw"


# ── Cancel ────────────────────────────────────────────────────────────────────

@router.message(F.text == "❌ انصراف")
async def cancel_any(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("عملیات لغو شد.", reply_markup=homework_menu_keyboard())


# ── View All Homeworks ────────────────────────────────────────────────────────

@router.message(F.text == "📋 مشاهده تکالیف")
async def view_homeworks(message: Message, session: AsyncSession) -> None:
    svc = HomeworkService(session)
    homeworks = await svc.list_homeworks(message.from_user.id)
    if not homeworks:
        await message.answer("هیچ تکلیفی ثبت نشده است.")
        return
    await message.answer(
        "تکلیفی را برای مشاهده جزئیات انتخاب کنید:",
        reply_markup=homeworks_list_keyboard(homeworks, "view_hw"),
    )


@router.callback_query(F.data.startswith("view_hw:"))
async def view_hw_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    hw_id = int(callback.data.split(":")[1])
    svc = HomeworkService(session)
    hw = await svc.get_homework(callback.from_user.id, hw_id)
    if not hw:
        await callback.answer("❌ تکلیف یافت نشد.", show_alert=True)
        return
    text = svc.format_homework(hw)
    await callback.message.edit_text(
        text,
        reply_markup=homework_actions_keyboard(hw_id, hw.status),
        parse_mode="Markdown",
    )
    await callback.answer()


# ── Add Homework ──────────────────────────────────────────────────────────────

@router.message(F.text == "➕ افزودن تکلیف")
async def add_hw_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    svc = CourseService(session)
    courses = await svc.list_courses(message.from_user.id)
    if not courses:
        await message.answer("⚠️ ابتدا باید حداقل یک درس ثبت کنید.")
        return
    await state.set_state(AddHomeworkStates.select_course)
    await message.answer(
        "📚 برای کدام درس تکلیف دارید؟",
        reply_markup=courses_list_keyboard(courses, "hw_course"),
    )


@router.callback_query(AddHomeworkStates.select_course, F.data.startswith("hw_course:"))
async def add_hw_course(callback: CallbackQuery, state: FSMContext) -> None:
    course_id = int(callback.data.split(":")[1])
    await state.update_data(hw_course_id=course_id)
    await state.set_state(AddHomeworkStates.select_priority)
    await callback.message.edit_text(
        "🎯 اولویت تکلیف را انتخاب کنید:",
        reply_markup=priority_keyboard("hw_priority"),
    )
    await callback.answer()


@router.callback_query(AddHomeworkStates.select_priority, F.data.startswith("hw_priority:"))
async def add_hw_priority(callback: CallbackQuery, state: FSMContext) -> None:
    priority = callback.data.split(":")[1]
    await state.update_data(hw_priority=priority)
    await state.set_state(AddHomeworkStates.enter_year)
    await callback.message.edit_text(
        "📅 سال تحویل تکلیف را انتخاب کنید:",
        reply_markup=jalali_year_keyboard(DATE_PREFIX),
    )
    await callback.answer()


@router.callback_query(AddHomeworkStates.enter_year, F.data.startswith(f"{DATE_PREFIX}_year:"))
async def add_hw_year(callback: CallbackQuery, state: FSMContext) -> None:
    year = int(callback.data.split(":")[1])
    await state.update_data(hw_year=year)
    await state.set_state(AddHomeworkStates.enter_month)
    await callback.message.edit_text(
        "📅 ماه را انتخاب کنید:",
        reply_markup=jalali_month_keyboard(DATE_PREFIX, year),
    )
    await callback.answer()


@router.callback_query(AddHomeworkStates.enter_month, F.data.startswith(f"{DATE_PREFIX}_month:"))
async def add_hw_month(callback: CallbackQuery, state: FSMContext) -> None:
    parts = callback.data.split(":")
    year = int(parts[1])
    month = int(parts[2])
    await state.update_data(hw_month=month)
    await state.set_state(AddHomeworkStates.enter_day)
    await callback.message.edit_text(
        "📅 روز را انتخاب کنید:",
        reply_markup=jalali_day_keyboard(DATE_PREFIX, year, month),
    )
    await callback.answer()


@router.callback_query(AddHomeworkStates.enter_day, F.data.startswith(f"{DATE_PREFIX}_day:"))
async def add_hw_day(callback: CallbackQuery, state: FSMContext) -> None:
    parts = callback.data.split(":")
    year = int(parts[1])
    month = int(parts[2])
    day = int(parts[3])
    await state.update_data(hw_day=day)
    await state.set_state(AddHomeworkStates.enter_description)
    await callback.message.edit_text(
        f"📅 تاریخ انتخاب‌شده: {year}/{month:02d}/{day:02d}\n\n"
        "📝 توضیحات تکلیف را وارد کنید:",
    )
    await callback.answer()


@router.message(AddHomeworkStates.enter_description)
async def add_hw_description(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    data = await state.get_data()
    svc = HomeworkService(session)
    hw, err = await svc.add_homework(
        user_id=message.from_user.id,
        course_id=data["hw_course_id"],
        priority=data["hw_priority"],
        jalali_year=data["hw_year"],
        jalali_month=data["hw_month"],
        jalali_day=data["hw_day"],
        description=message.text or "",
    )
    await state.clear()
    if err:
        await message.answer(err, reply_markup=homework_menu_keyboard())
    else:
        await message.answer(
            f"✅ تکلیف با موفقیت ثبت شد!\n\n{svc.format_homework(hw)}",
            reply_markup=homework_menu_keyboard(),
            parse_mode="Markdown",
        )


# ── Mark as Completed ─────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("hw_complete:"))
async def hw_mark_completed(callback: CallbackQuery, session: AsyncSession) -> None:
    hw_id = int(callback.data.split(":")[1])
    svc = HomeworkService(session)
    hw, err = await svc.mark_completed(callback.from_user.id, hw_id)
    if err:
        await callback.answer(err, show_alert=True)
        return
    text = svc.format_homework(hw)
    await callback.message.edit_text(
        f"✅ تکلیف تکمیل شد!\n\n{text}",
        reply_markup=homework_actions_keyboard(hw_id, hw.status),
        parse_mode="Markdown",
    )
    await callback.answer("✅ تکمیل شد!")


# ── Today's Homework ──────────────────────────────────────────────────────────

@router.message(F.text == "📌 تکالیف امروز")
async def today_homeworks(message: Message, session: AsyncSession) -> None:
    svc = HomeworkService(session)
    homeworks = await svc.get_today(message.from_user.id)
    if not homeworks:
        await message.answer("📌 هیچ تکلیفی برای امروز ثبت نشده است.")
        return
    lines = [f"📌 *تکالیف امروز:*\n"]
    for hw in homeworks:
        lines.append(svc.format_homework(hw))
        lines.append("─" * 20)
    await message.answer("\n".join(lines), parse_mode="Markdown")


# ── This Week's Homework ──────────────────────────────────────────────────────

@router.message(F.text == "📆 تکالیف این هفته")
async def week_homeworks(message: Message, session: AsyncSession) -> None:
    svc = HomeworkService(session)
    homeworks = await svc.get_this_week(message.from_user.id)
    if not homeworks:
        await message.answer("📆 هیچ تکلیفی برای این هفته ثبت نشده است.")
        return
    lines = [f"📆 *تکالیف این هفته:*\n"]
    for hw in homeworks:
        lines.append(svc.format_homework(hw))
        lines.append("─" * 20)
    await message.answer("\n".join(lines), parse_mode="Markdown")


# ── Edit Homework ─────────────────────────────────────────────────────────────

@router.message(F.text == "✏️ ویرایش تکلیف")
async def edit_hw_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    svc = HomeworkService(session)
    homeworks = await svc.list_homeworks(message.from_user.id)
    if not homeworks:
        await message.answer("هیچ تکلیفی برای ویرایش وجود ندارد.")
        return
    await state.set_state(EditHomeworkStates.select_homework)
    await message.answer(
        "تکلیفی که می‌خواهید ویرایش کنید را انتخاب کنید:",
        reply_markup=homeworks_list_keyboard(homeworks, "select_edit_hw"),
    )


@router.callback_query(EditHomeworkStates.select_homework, F.data.startswith("select_edit_hw:"))
async def edit_hw_select(callback: CallbackQuery, state: FSMContext) -> None:
    hw_id = int(callback.data.split(":")[1])
    await state.update_data(edit_hw_id=hw_id)
    await state.set_state(EditHomeworkStates.select_field)
    await callback.message.edit_text(
        "کدام فیلد را ویرایش می‌کنید؟",
        reply_markup=homework_edit_field_keyboard(hw_id),
    )
    await callback.answer()


@router.callback_query(
    EditHomeworkStates.select_field, F.data.startswith("hw_edit_field:")
)
async def edit_hw_field(callback: CallbackQuery, state: FSMContext) -> None:
    parts = callback.data.split(":")
    field = parts[1]
    hw_id = int(parts[2])
    await state.update_data(edit_hw_field=field, edit_hw_id=hw_id)

    if field == "desc":
        await state.set_state(EditHomeworkStates.enter_new_value)
        await callback.message.edit_text("📝 توضیحات جدید را وارد کنید:")
    elif field == "date":
        await state.set_state(AddHomeworkStates.enter_year)
        await state.update_data(hw_year=None, is_edit=True)
        await callback.message.edit_text(
            "📅 سال جدید را انتخاب کنید:",
            reply_markup=jalali_year_keyboard(DATE_PREFIX),
        )
    elif field == "priority":
        await state.set_state(EditHomeworkStates.enter_new_value)
        await state.update_data(edit_hw_field="priority")
        await callback.message.edit_text(
            "🎯 اولویت جدید را انتخاب کنید:",
            reply_markup=priority_keyboard("hw_edit_priority"),
        )
    await callback.answer()


@router.message(EditHomeworkStates.enter_new_value)
async def edit_hw_new_value(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    data = await state.get_data()
    hw_id = data["edit_hw_id"]
    field = data["edit_hw_field"]
    svc = HomeworkService(session)

    if field == "desc":
        hw, err = await svc.edit_description(message.from_user.id, hw_id, message.text or "")
    else:
        hw, err = None, "❌ عملیات نامعتبر."

    await state.clear()
    if err:
        await message.answer(err, reply_markup=homework_menu_keyboard())
    else:
        await message.answer(
            f"✅ تکلیف بروزرسانی شد!\n\n{svc.format_homework(hw)}",
            reply_markup=homework_menu_keyboard(),
            parse_mode="Markdown",
        )


@router.callback_query(F.data.startswith("hw_edit_priority:"))
async def edit_hw_priority_select(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    priority = callback.data.split(":")[1]
    data = await state.get_data()
    hw_id = data.get("edit_hw_id")
    svc = HomeworkService(session)
    hw, err = await svc.edit_priority(callback.from_user.id, hw_id, priority)
    await state.clear()
    if err:
        await callback.message.edit_text(err)
    else:
        await callback.message.edit_text(
            f"✅ اولویت بروزرسانی شد!\n\n{svc.format_homework(hw)}",
            parse_mode="Markdown",
        )
    await callback.answer()


# ── Delete Homework ───────────────────────────────────────────────────────────

@router.message(F.text == "🗑 حذف تکلیف")
async def delete_hw_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    svc = HomeworkService(session)
    homeworks = await svc.list_homeworks(message.from_user.id)
    if not homeworks:
        await message.answer("هیچ تکلیفی برای حذف وجود ندارد.")
        return
    await state.set_state(DeleteHomeworkStates.confirm)
    await message.answer(
        "تکلیفی که می‌خواهید حذف کنید را انتخاب کنید:",
        reply_markup=homeworks_list_keyboard(homeworks, "confirm_del_hw"),
    )


@router.callback_query(DeleteHomeworkStates.confirm, F.data.startswith("confirm_del_hw:"))
async def delete_hw_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    hw_id = int(callback.data.split(":")[1])
    await state.update_data(del_hw_id=hw_id)
    await callback.message.edit_text(
        "⚠️ آیا مطمئن هستید که می‌خواهید این تکلیف را حذف کنید؟",
        reply_markup=confirm_keyboard("do_del_hw:yes", "do_del_hw:no"),
    )
    await callback.answer()


@router.callback_query(F.data == "do_del_hw:yes")
async def delete_hw_yes(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    hw_id = data.get("del_hw_id")
    await state.clear()
    svc = HomeworkService(session)
    ok, err = await svc.delete_homework(callback.from_user.id, hw_id)
    if ok:
        await callback.message.edit_text("✅ تکلیف با موفقیت حذف شد.")
    else:
        await callback.message.edit_text(err)
    await callback.answer()


@router.callback_query(F.data == "do_del_hw:no")
async def delete_hw_no(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("❌ عملیات حذف لغو شد.")
    await callback.answer()


# ── Edit from detail view ─────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("hw_edit:"))
async def hw_edit_from_detail(callback: CallbackQuery, state: FSMContext) -> None:
    hw_id = int(callback.data.split(":")[1])
    await state.update_data(edit_hw_id=hw_id)
    await state.set_state(EditHomeworkStates.select_field)
    await callback.message.edit_text(
        "کدام فیلد را ویرایش می‌کنید؟",
        reply_markup=homework_edit_field_keyboard(hw_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("hw_delete:"))
async def hw_delete_from_detail(callback: CallbackQuery, state: FSMContext) -> None:
    hw_id = int(callback.data.split(":")[1])
    await state.update_data(del_hw_id=hw_id)
    await state.set_state(DeleteHomeworkStates.confirm)
    await callback.message.edit_text(
        "⚠️ آیا مطمئن هستید که می‌خواهید این تکلیف را حذف کنید؟",
        reply_markup=confirm_keyboard("do_del_hw:yes", "do_del_hw:no"),
    )
    await callback.answer()
