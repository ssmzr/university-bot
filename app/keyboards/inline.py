"""
InlineKeyboardMarkup builders for all interactive flows.
"""
from __future__ import annotations

from typing import List, Optional

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.database.models.course import Course
from app.database.models.homework import Homework
from app.database.models.exam import Exam
from app.utils.constants import (
    VALID_UNITS,
    TIME_SLOTS,
    WEEKDAYS,
    PRIORITY_DISPLAY,
    NO_CLASS,
    NO_CLASS_DISPLAY,
    STATUS_PENDING,
)
from app.utils.jalali import format_jalali


# ── Generic helpers ───────────────────────────────────────────────────────────

def confirm_keyboard(confirm_data: str, cancel_data: str) -> InlineKeyboardMarkup:
    """Yes/No confirmation keyboard."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ بله", callback_data=confirm_data),
            InlineKeyboardButton(text="❌ خیر", callback_data=cancel_data),
        ]
    ])


# ── Course keyboards ──────────────────────────────────────────────────────────

def units_keyboard() -> InlineKeyboardMarkup:
    """Keyboard to choose course units (1-4)."""
    builder = InlineKeyboardBuilder()
    for u in VALID_UNITS:
        builder.button(text=str(u), callback_data=f"units:{u}")
    builder.adjust(4)
    return builder.as_markup()


def courses_list_keyboard(
    courses: List[Course],
    action: str,
    include_cancel: bool = True,
) -> InlineKeyboardMarkup:
    """
    List courses as inline buttons.

    Args:
        courses: List of Course objects.
        action: Callback prefix, e.g. 'edit_course', 'del_course', 'hw_course'.
        include_cancel: Whether to add a cancel button.
    """
    builder = InlineKeyboardBuilder()
    for c in courses:
        builder.button(
            text=f"📚 {c.name} | {c.units} واحد",
            callback_data=f"{action}:{c.id}",
        )
    if include_cancel:
        builder.button(text="❌ انصراف", callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()


def course_edit_field_keyboard(course_id: int) -> InlineKeyboardMarkup:
    """Choose which field of a course to edit."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 نام درس", callback_data=f"edit_field:name:{course_id}")],
        [InlineKeyboardButton(text="🔢 واحد", callback_data=f"edit_field:units:{course_id}")],
        [InlineKeyboardButton(text="❌ انصراف", callback_data="cancel")],
    ])


# ── Schedule keyboards ────────────────────────────────────────────────────────

def schedule_course_keyboard(
    courses: List[Course],
    weekday_idx: int,
    slot_idx: int,
) -> InlineKeyboardMarkup:
    """
    Show courses + No Class for schedule registration.

    Args:
        courses: User's courses.
        weekday_idx: 0–4 (Saturday–Wednesday).
        slot_idx: 0–4 (index into TIME_SLOTS).
    """
    builder = InlineKeyboardBuilder()
    for c in courses:
        builder.button(
            text=f"📚 {c.name}",
            callback_data=f"sched_course:{c.id}:{weekday_idx}:{slot_idx}",
        )
    builder.button(
        text=f"⬜ {NO_CLASS_DISPLAY}",
        callback_data=f"sched_course:{NO_CLASS}:{weekday_idx}:{slot_idx}",
    )
    builder.adjust(1)
    return builder.as_markup()


def weekdays_keyboard(action: str) -> InlineKeyboardMarkup:
    """Show valid weekdays as buttons."""
    builder = InlineKeyboardBuilder()
    for idx, day in enumerate(WEEKDAYS):
        builder.button(text=day, callback_data=f"{action}:{idx}")
    builder.button(text="❌ انصراف", callback_data="cancel")
    builder.adjust(2)
    return builder.as_markup()


def timeslots_keyboard(action: str, weekday_idx: int) -> InlineKeyboardMarkup:
    """Show time slots for a given weekday."""
    builder = InlineKeyboardBuilder()
    for idx, slot in enumerate(TIME_SLOTS):
        builder.button(text=slot, callback_data=f"{action}:{weekday_idx}:{idx}")
    builder.button(text="❌ انصراف", callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()


# ── Priority keyboard ─────────────────────────────────────────────────────────

def priority_keyboard(action_prefix: str) -> InlineKeyboardMarkup:
    """Priority selection keyboard."""
    builder = InlineKeyboardBuilder()
    for key, label in PRIORITY_DISPLAY.items():
        builder.button(text=label, callback_data=f"{action_prefix}:{key}")
    builder.adjust(1)
    return builder.as_markup()


# ── Homework keyboards ────────────────────────────────────────────────────────

def homeworks_list_keyboard(
    homeworks: List[Homework],
    action: str,
) -> InlineKeyboardMarkup:
    """List homeworks as inline buttons."""
    from app.utils.constants import PRIORITY_EMOJI
    builder = InlineKeyboardBuilder()
    for hw in homeworks:
        emoji = PRIORITY_EMOJI.get(hw.priority, "")
        date_str = format_jalali(hw.due_date)
        label = f"{emoji} {hw.course.name} | {date_str}"
        builder.button(text=label, callback_data=f"{action}:{hw.id}")
    builder.button(text="❌ انصراف", callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()


def homework_actions_keyboard(hw_id: int, status: str) -> InlineKeyboardMarkup:
    """Action buttons for a single homework item."""
    buttons = []
    if status == STATUS_PENDING:
        buttons.append([
            InlineKeyboardButton(
                text="✅ تکمیل شد",
                callback_data=f"hw_complete:{hw_id}",
            )
        ])
    buttons.append([
        InlineKeyboardButton(text="✏️ ویرایش", callback_data=f"hw_edit:{hw_id}"),
        InlineKeyboardButton(text="🗑 حذف", callback_data=f"hw_delete:{hw_id}"),
    ])
    buttons.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def homework_edit_field_keyboard(hw_id: int) -> InlineKeyboardMarkup:
    """Choose which field of homework to edit."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 توضیحات", callback_data=f"hw_edit_field:desc:{hw_id}")],
        [InlineKeyboardButton(text="📅 تاریخ", callback_data=f"hw_edit_field:date:{hw_id}")],
        [InlineKeyboardButton(text="🎯 اولویت", callback_data=f"hw_edit_field:priority:{hw_id}")],
        [InlineKeyboardButton(text="❌ انصراف", callback_data="cancel")],
    ])


# ── Exam keyboards ────────────────────────────────────────────────────────────

def exams_list_keyboard(
    exams: List[Exam],
    action: str,
) -> InlineKeyboardMarkup:
    """List exams as inline buttons."""
    from app.utils.constants import PRIORITY_EMOJI
    builder = InlineKeyboardBuilder()
    for exam in exams:
        emoji = PRIORITY_EMOJI.get(exam.priority, "")
        date_str = format_jalali(exam.exam_date)
        label = f"{emoji} {exam.course.name} | {date_str}"
        builder.button(text=label, callback_data=f"{action}:{exam.id}")
    builder.button(text="❌ انصراف", callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()


def exam_actions_keyboard(exam_id: int) -> InlineKeyboardMarkup:
    """Action buttons for a single exam."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✏️ ویرایش", callback_data=f"exam_edit:{exam_id}"),
            InlineKeyboardButton(text="🗑 حذف", callback_data=f"exam_delete:{exam_id}"),
        ],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="back")],
    ])


def exam_edit_field_keyboard(exam_id: int) -> InlineKeyboardMarkup:
    """Choose which field of exam to edit."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 تاریخ", callback_data=f"exam_edit_field:date:{exam_id}")],
        [InlineKeyboardButton(text="⏰ ساعت", callback_data=f"exam_edit_field:time:{exam_id}")],
        [InlineKeyboardButton(text="📍 مکان", callback_data=f"exam_edit_field:location:{exam_id}")],
        [InlineKeyboardButton(text="📝 توضیحات", callback_data=f"exam_edit_field:desc:{exam_id}")],
        [InlineKeyboardButton(text="🎯 اولویت", callback_data=f"exam_edit_field:priority:{exam_id}")],
        [InlineKeyboardButton(text="❌ انصراف", callback_data="cancel")],
    ])


# ── Jalali date picker ────────────────────────────────────────────────────────

def jalali_year_keyboard(action_prefix: str) -> InlineKeyboardMarkup:
    """Simple year picker around current Jalali year."""
    import jdatetime
    current_year = jdatetime.date.today().year
    builder = InlineKeyboardBuilder()
    for y in range(current_year, current_year + 3):
        builder.button(text=str(y), callback_data=f"{action_prefix}_year:{y}")
    builder.adjust(3)
    return builder.as_markup()


def jalali_month_keyboard(action_prefix: str, year: int) -> InlineKeyboardMarkup:
    """Month picker for a given year."""
    from app.utils.constants import JALALI_MONTHS
    builder = InlineKeyboardBuilder()
    for m, name in JALALI_MONTHS.items():
        builder.button(text=name, callback_data=f"{action_prefix}_month:{year}:{m}")
    builder.adjust(3)
    return builder.as_markup()


def jalali_day_keyboard(
    action_prefix: str, year: int, month: int
) -> InlineKeyboardMarkup:
    """Day picker for a given Jalali year and month."""
    import jdatetime
    # Determine max days in month
    if month <= 6:
        max_day = 31
    elif month <= 11:
        max_day = 30
    else:
        max_day = 29 if not jdatetime.date(year, 1, 1).isleap() else 30

    builder = InlineKeyboardBuilder()
    for d in range(1, max_day + 1):
        builder.button(
            text=str(d),
            callback_data=f"{action_prefix}_day:{year}:{month}:{d}",
        )
    builder.adjust(7)
    return builder.as_markup()
