"""
Handlers for the Courses section: view, add, edit, delete.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.inline import (
    courses_list_keyboard, course_edit_field_keyboard,
    units_keyboard, confirm_keyboard,
)
from app.keyboards.reply import courses_menu_keyboard, cancel_keyboard
from app.services.course_service import CourseService
from app.states.states import AddCourseStates, EditCourseStates, DeleteCourseStates
from app.utils.constants import VALID_UNITS

router = Router(name="courses")

# ── Cancel helper ─────────────────────────────────────────────────────────────

@router.message(F.text == "❌ انصراف")
async def cancel_any(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("عملیات لغو شد.", reply_markup=courses_menu_keyboard())


# ── View Courses ──────────────────────────────────────────────────────────────

@router.message(F.text == "📋 مشاهده دروس")
async def view_courses(message: Message, session: AsyncSession) -> None:
    svc = CourseService(session)
    courses = await svc.list_courses(message.from_user.id)
    if not courses:
        await message.answer("هیچ درسی ثبت نشده است.")
        return

    lines = []
    for i, c in enumerate(courses, 1):
        lines.append(f"{i}. 📚 {c.name} | {c.units} واحد")

    await message.answer("\n".join(lines))


# ── Add Course ────────────────────────────────────────────────────────────────

@router.message(F.text == "➕ افزودن درس")
async def add_course_start(message: Message, state: FSMContext) -> None:
    await state.set_state(AddCourseStates.waiting_name)
    await message.answer(
        "📚 نام درس را وارد کنید:\n(مثال: طراحی منطق)",
        reply_markup=cancel_keyboard(),
    )


@router.message(AddCourseStates.waiting_name)
async def add_course_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if not name:
        await message.answer("❌ نام درس نمی‌تواند خالی باشد.")
        return
    if len(name) > 100:
        await message.answer("❌ نام درس نباید بیشتر از ۱۰۰ کاراکتر باشد.")
        return

    await state.update_data(course_name=name)
    await state.set_state(AddCourseStates.waiting_units)
    await message.answer(
        f"✅ نام درس: «{name}»\n\nحالا تعداد واحد را انتخاب کنید:",
        reply_markup=units_keyboard(),
    )


@router.callback_query(AddCourseStates.waiting_units, F.data.startswith("units:"))
async def add_course_units(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    units = int(callback.data.split(":")[1])
    data = await state.get_data()
    name = data["course_name"]

    svc = CourseService(session)
    course, err = await svc.add_course(callback.from_user.id, name, units)

    await state.clear()
    if err:
        await callback.message.edit_text(err)
    else:
        await callback.message.edit_text(
            f"✅ درس با موفقیت ثبت شد!\n\n📚 {course.name} | {course.units} واحد"
        )
    await callback.answer()


# ── Edit Course ───────────────────────────────────────────────────────────────

@router.message(F.text == "✏️ ویرایش درس")
async def edit_course_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    svc = CourseService(session)
    courses = await svc.list_courses(message.from_user.id)
    if not courses:
        await message.answer("هیچ درسی برای ویرایش وجود ندارد.")
        return

    await state.set_state(EditCourseStates.select_course)
    await message.answer(
        "درسی که می‌خواهید ویرایش کنید را انتخاب کنید:",
        reply_markup=courses_list_keyboard(courses, "select_edit_course"),
    )


@router.callback_query(EditCourseStates.select_course, F.data.startswith("select_edit_course:"))
async def edit_course_select(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    course_id = int(callback.data.split(":")[1])
    svc = CourseService(session)
    course = await svc.get_course(callback.from_user.id, course_id)
    if not course:
        await callback.answer("❌ درس یافت نشد.")
        return

    await state.update_data(edit_course_id=course_id)
    await state.set_state(EditCourseStates.select_field)
    await callback.message.edit_text(
        f"درس: *{course.name}*\n\nکدام فیلد را ویرایش می‌کنید؟",
        reply_markup=course_edit_field_keyboard(course_id),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(EditCourseStates.select_field, F.data.startswith("edit_field:name:"))
async def edit_field_name(callback: CallbackQuery, state: FSMContext) -> None:
    course_id = int(callback.data.split(":")[2])
    await state.update_data(edit_course_id=course_id, edit_field="name")
    await state.set_state(EditCourseStates.waiting_new_name)
    await callback.message.edit_text("📝 نام جدید درس را وارد کنید:")
    await callback.answer()


@router.callback_query(EditCourseStates.select_field, F.data.startswith("edit_field:units:"))
async def edit_field_units(callback: CallbackQuery, state: FSMContext) -> None:
    course_id = int(callback.data.split(":")[2])
    await state.update_data(edit_course_id=course_id, edit_field="units")
    await state.set_state(EditCourseStates.waiting_new_units)
    await callback.message.edit_text(
        "🔢 واحد جدید را انتخاب کنید:",
        reply_markup=units_keyboard(),
    )
    await callback.answer()


@router.message(EditCourseStates.waiting_new_name)
async def edit_course_new_name(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    course_id = data["edit_course_id"]
    svc = CourseService(session)
    course, err = await svc.edit_course_name(message.from_user.id, course_id, message.text or "")
    await state.clear()
    if err:
        await message.answer(err, reply_markup=courses_menu_keyboard())
    else:
        await message.answer(
            f"✅ نام درس با موفقیت به «{course.name}» تغییر یافت.",
            reply_markup=courses_menu_keyboard(),
        )


@router.callback_query(EditCourseStates.waiting_new_units, F.data.startswith("units:"))
async def edit_course_new_units(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    course_id = data["edit_course_id"]
    new_units = int(callback.data.split(":")[1])
    svc = CourseService(session)
    course, err = await svc.edit_course_units(callback.from_user.id, course_id, new_units)
    await state.clear()
    if err:
        await callback.message.edit_text(err)
    else:
        await callback.message.edit_text(
            f"✅ واحد درس «{course.name}» به {course.units} تغییر یافت."
        )
    await callback.answer()


# ── Delete Course ─────────────────────────────────────────────────────────────

@router.message(F.text == "🗑 حذف درس")
async def delete_course_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    svc = CourseService(session)
    courses = await svc.list_courses(message.from_user.id)
    if not courses:
        await message.answer("هیچ درسی برای حذف وجود ندارد.")
        return

    await state.set_state(DeleteCourseStates.confirm)
    await message.answer(
        "درسی که می‌خواهید حذف کنید را انتخاب کنید:",
        reply_markup=courses_list_keyboard(courses, "confirm_del_course"),
    )


@router.callback_query(DeleteCourseStates.confirm, F.data.startswith("confirm_del_course:"))
async def delete_course_confirm(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    course_id = int(callback.data.split(":")[1])
    svc = CourseService(session)
    course = await svc.get_course(callback.from_user.id, course_id)
    if not course:
        await callback.answer("❌ درس یافت نشد.", show_alert=True)
        await state.clear()
        return

    await state.update_data(del_course_id=course_id)
    await callback.message.edit_text(
        f"⚠️ آیا مطمئن هستید که می‌خواهید درس «*{course.name}*» را حذف کنید؟\n"
        "تمام تکالیف و امتحانات مرتبط نیز حذف می‌شوند.",
        reply_markup=confirm_keyboard("do_del_course:yes", "do_del_course:no"),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "do_del_course:yes")
async def delete_course_yes(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    course_id = data.get("del_course_id")
    await state.clear()
    if not course_id:
        await callback.answer("❌ اطلاعات درس یافت نشد.", show_alert=True)
        return
    svc = CourseService(session)
    ok, err = await svc.delete_course(callback.from_user.id, course_id)
    if ok:
        await callback.message.edit_text("✅ درس با موفقیت حذف شد.")
    else:
        await callback.message.edit_text(err)
    await callback.answer()


@router.callback_query(F.data == "do_del_course:no")
async def delete_course_no(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("❌ عملیات حذف لغو شد.")
    await callback.answer()


# ── Global cancel callback ────────────────────────────────────────────────────

@router.callback_query(F.data == "cancel")
async def cancel_callback(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("عملیات لغو شد.")
    await callback.answer()
