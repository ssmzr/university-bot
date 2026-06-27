"""
Handlers for Classes/Schedule section.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.inline import (
    schedule_course_keyboard, confirm_keyboard,
    weekdays_keyboard, timeslots_keyboard, courses_list_keyboard,
)
from app.keyboards.reply import classes_menu_keyboard, cancel_keyboard
from app.services.course_service import CourseService
from app.services.schedule_service import ScheduleService
from app.states.states import RegisterScheduleStates, EditScheduleStates, DeleteScheduleStates
from app.utils.constants import WEEKDAYS, TIME_SLOTS, NO_CLASS

router = Router(name="classes")

# ── Helper to build step key ──────────────────────────────────────────────────

def _step_key(weekday: int, slot: int) -> str:
    return f"{weekday}:{slot}"


def _next_step(weekday: int, slot: int) -> tuple[int, int] | None:
    """Return next (weekday, slot) or None if done."""
    slot += 1
    if slot >= len(TIME_SLOTS):
        slot = 0
        weekday += 1
    if weekday >= len(WEEKDAYS):
        return None
    return weekday, slot


# ── Cancel ────────────────────────────────────────────────────────────────────

@router.message(F.text == "❌ انصراف")
async def cancel_any(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("عملیات لغو شد.", reply_markup=classes_menu_keyboard())


# ── Register Weekly Schedule Wizard ───────────────────────────────────────────

@router.message(F.text == "📝 ثبت برنامه هفتگی")
async def register_schedule_start(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    svc = CourseService(session)
    courses = await svc.list_courses(message.from_user.id)
    if not courses:
        await message.answer(
            "⚠️ ابتدا باید حداقل یک درس ثبت کنید.\n"
            "از بخش «📚 دروس» یک درس اضافه کنید."
        )
        return

    # Start from Saturday, 08:00-10:00
    await state.set_state(RegisterScheduleStates.selecting_course)
    await state.update_data(reg_weekday=0, reg_slot=0, reg_courses=[c.id for c in courses])

    await message.answer(
        f"📅 ثبت برنامه هفتگی شروع می‌شود.\n\n"
        f"*{WEEKDAYS[0]}* | {TIME_SLOTS[0]}\n\nکدام درس دارید؟",
        reply_markup=schedule_course_keyboard(courses, 0, 0),
        parse_mode="Markdown",
    )


@router.callback_query(
    RegisterScheduleStates.selecting_course,
    F.data.startswith("sched_course:"),
)
async def sched_course_selected(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    parts = callback.data.split(":")
    # parts: sched_course:<course_id|no_class>:<weekday>:<slot>
    raw_course = parts[1]
    weekday_idx = int(parts[2])
    slot_idx = int(parts[3])

    course_id = None if raw_course == NO_CLASS else int(raw_course)

    if course_id is not None:
        # Need location
        await state.update_data(
            pending_weekday=weekday_idx,
            pending_slot=slot_idx,
            pending_course_id=course_id,
        )
        await state.set_state(RegisterScheduleStates.entering_location)
        await callback.message.edit_text(
            f"📍 مکان کلاس را وارد کنید:\n(مثال: دانشکده کامپیوتر، اتاق ۱۳)"
        )
        await callback.answer()
        return

    # No class – save and move on
    svc = ScheduleService(session)
    await svc.save_slot(callback.from_user.id, weekday_idx, slot_idx, None, None)
    await _advance_wizard(callback, state, session, weekday_idx, slot_idx)


@router.message(RegisterScheduleStates.entering_location)
async def sched_location_entered(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    data = await state.get_data()
    weekday_idx = data["pending_weekday"]
    slot_idx = data["pending_slot"]
    course_id = data["pending_course_id"]
    location = (message.text or "").strip() or None

    svc = ScheduleService(session)
    ok, err = await svc.save_slot(
        message.from_user.id, weekday_idx, slot_idx, course_id, location
    )
    if not ok:
        await message.answer(err)
        return

    await state.set_state(RegisterScheduleStates.selecting_course)

    next_step = _next_step(weekday_idx, slot_idx)
    if next_step is None:
        await state.clear()
        await message.answer(
            "✅ برنامه هفتگی با موفقیت ثبت شد!",
            reply_markup=classes_menu_keyboard(),
        )
        return

    nw, ns = next_step
    course_svc = CourseService(session)
    courses = await course_svc.list_courses(message.from_user.id)

    await message.answer(
        f"*{WEEKDAYS[nw]}* | {TIME_SLOTS[ns]}\n\nکدام درس دارید؟",
        reply_markup=schedule_course_keyboard(courses, nw, ns),
        parse_mode="Markdown",
    )


async def _advance_wizard(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
    weekday_idx: int,
    slot_idx: int,
) -> None:
    """Advance registration wizard to next slot."""
    next_step = _next_step(weekday_idx, slot_idx)
    if next_step is None:
        await state.clear()
        await callback.message.edit_text("✅ برنامه هفتگی با موفقیت ثبت شد!")
        await callback.answer()
        return

    nw, ns = next_step
    course_svc = CourseService(session)
    courses = await course_svc.list_courses(callback.from_user.id)

    await callback.message.edit_text(
        f"*{WEEKDAYS[nw]}* | {TIME_SLOTS[ns]}\n\nکدام درس دارید؟",
        reply_markup=schedule_course_keyboard(courses, nw, ns),
        parse_mode="Markdown",
    )
    await callback.answer()


# ── Today's Schedule ──────────────────────────────────────────────────────────

@router.message(F.text == "📅 امروز")
async def today_schedule(message: Message, session: AsyncSession) -> None:
    svc = ScheduleService(session)
    day_name, slots = await svc.get_today_schedule(message.from_user.id)
    if not day_name:
        await message.answer("📅 امروز تعطیل است (پنجشنبه یا جمعه).")
        return
    text = svc.format_schedule_text(day_name, slots)
    await message.answer(text, parse_mode="Markdown")


# ── Tomorrow's Schedule ───────────────────────────────────────────────────────

@router.message(F.text == "📅 فردا")
async def tomorrow_schedule(message: Message, session: AsyncSession) -> None:
    svc = ScheduleService(session)
    day_name, slots = await svc.get_tomorrow_schedule(message.from_user.id)
    if not day_name:
        await message.answer("📅 فردا تعطیل است (پنجشنبه یا جمعه).")
        return
    text = svc.format_schedule_text(day_name, slots)
    await message.answer(text, parse_mode="Markdown")


# ── Weekly Schedule ───────────────────────────────────────────────────────────

@router.message(F.text == "📆 برنامه هفتگی")
async def weekly_schedule(message: Message, session: AsyncSession) -> None:
    svc = ScheduleService(session)
    all_slots = await svc.get_all_schedules(message.from_user.id)
    text = svc.format_weekly_text(all_slots)
    await message.answer(text, parse_mode="Markdown")


# ── Edit Schedule (single slot) ───────────────────────────────────────────────

@router.message(F.text == "✏️ ویرایش برنامه")
async def edit_schedule_start(message: Message, state: FSMContext) -> None:
    await state.set_state(EditScheduleStates.select_day)
    await message.answer(
        "روزی که می‌خواهید ویرایش کنید را انتخاب کنید:",
        reply_markup=weekdays_keyboard("edit_sched_day"),
    )


@router.callback_query(EditScheduleStates.select_day, F.data.startswith("edit_sched_day:"))
async def edit_sched_day(callback: CallbackQuery, state: FSMContext) -> None:
    weekday_idx = int(callback.data.split(":")[1])
    await state.update_data(edit_weekday=weekday_idx)
    await state.set_state(EditScheduleStates.select_slot)
    await callback.message.edit_text(
        f"بازه زمانی روز *{WEEKDAYS[weekday_idx]}* را انتخاب کنید:",
        reply_markup=timeslots_keyboard("edit_sched_slot", weekday_idx),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(EditScheduleStates.select_slot, F.data.startswith("edit_sched_slot:"))
async def edit_sched_slot(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    parts = callback.data.split(":")
    weekday_idx = int(parts[1])
    slot_idx = int(parts[2])
    await state.update_data(edit_slot=slot_idx)
    await state.set_state(EditScheduleStates.select_course)

    svc = CourseService(session)
    courses = await svc.list_courses(callback.from_user.id)

    await callback.message.edit_text(
        f"*{WEEKDAYS[weekday_idx]}* | {TIME_SLOTS[slot_idx]}\n\nدرس جدید را انتخاب کنید:",
        reply_markup=schedule_course_keyboard(courses, weekday_idx, slot_idx),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(EditScheduleStates.select_course, F.data.startswith("sched_course:"))
async def edit_sched_course(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    parts = callback.data.split(":")
    raw_course = parts[1]
    weekday_idx = int(parts[2])
    slot_idx = int(parts[3])

    course_id = None if raw_course == NO_CLASS else int(raw_course)

    if course_id is not None:
        await state.update_data(
            pending_weekday=weekday_idx,
            pending_slot=slot_idx,
            pending_course_id=course_id,
        )
        await state.set_state(EditScheduleStates.entering_location)
        await callback.message.edit_text("📍 مکان کلاس را وارد کنید:")
        await callback.answer()
        return

    svc = ScheduleService(session)
    await svc.save_slot(callback.from_user.id, weekday_idx, slot_idx, None, None)
    await state.clear()
    await callback.message.edit_text("✅ برنامه با موفقیت بروزرسانی شد.")
    await callback.answer()


@router.message(EditScheduleStates.entering_location)
async def edit_sched_location(
    message: Message, state: FSMContext, session: AsyncSession
) -> None:
    data = await state.get_data()
    svc = ScheduleService(session)
    ok, err = await svc.save_slot(
        message.from_user.id,
        data["pending_weekday"],
        data["pending_slot"],
        data["pending_course_id"],
        (message.text or "").strip() or None,
    )
    await state.clear()
    if ok:
        await message.answer("✅ برنامه با موفقیت بروزرسانی شد.", reply_markup=classes_menu_keyboard())
    else:
        await message.answer(err, reply_markup=classes_menu_keyboard())


# ── Delete Schedule ───────────────────────────────────────────────────────────

@router.message(F.text == "🗑 حذف برنامه")
async def delete_schedule_start(message: Message, state: FSMContext) -> None:
    await state.set_state(DeleteScheduleStates.confirm)
    await message.answer(
        "⚠️ آیا مطمئن هستید که می‌خواهید *تمام* برنامه هفتگی را حذف کنید؟",
        reply_markup=confirm_keyboard("do_del_sched:yes", "do_del_sched:no"),
        parse_mode="Markdown",
    )


@router.callback_query(F.data == "do_del_sched:yes")
async def delete_schedule_yes(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
) -> None:
    await state.clear()
    svc = ScheduleService(session)
    await svc.delete_all(callback.from_user.id)
    await callback.message.edit_text("✅ برنامه هفتگی با موفقیت حذف شد.")
    await callback.answer()


@router.callback_query(F.data == "do_del_sched:no")
async def delete_schedule_no(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("❌ عملیات حذف لغو شد.")
    await callback.answer()
