"""
ReplyKeyboardMarkup builders for persistent menus.
"""
from __future__ import annotations

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove

from app.utils.constants import (
    MENU_COURSES, MENU_CLASSES, MENU_HOMEWORK,
    MENU_EXAMS, MENU_DASHBOARD, MENU_SETTINGS,
)

# ── Remove keyboard helper ────────────────────────────────────────────────────
remove_keyboard = ReplyKeyboardRemove()


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Main persistent menu with six sections."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=MENU_COURSES), KeyboardButton(text=MENU_CLASSES)],
            [KeyboardButton(text=MENU_HOMEWORK), KeyboardButton(text=MENU_EXAMS)],
            [KeyboardButton(text=MENU_DASHBOARD), KeyboardButton(text=MENU_SETTINGS)],
        ],
        resize_keyboard=True,
        persistent=True,
    )


def courses_menu_keyboard() -> ReplyKeyboardMarkup:
    """Courses sub-menu."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 مشاهده دروس"), KeyboardButton(text="➕ افزودن درس")],
            [KeyboardButton(text="✏️ ویرایش درس"), KeyboardButton(text="🗑 حذف درس")],
            [KeyboardButton(text="🔙 بازگشت به منو")],
        ],
        resize_keyboard=True,
    )


def classes_menu_keyboard() -> ReplyKeyboardMarkup:
    """Classes sub-menu."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📝 ثبت برنامه هفتگی"), KeyboardButton(text="📅 امروز")],
            [KeyboardButton(text="📅 فردا"), KeyboardButton(text="📆 برنامه هفتگی")],
            [KeyboardButton(text="✏️ ویرایش برنامه"), KeyboardButton(text="🗑 حذف برنامه")],
            [KeyboardButton(text="🔙 بازگشت به منو")],
        ],
        resize_keyboard=True,
    )


def homework_menu_keyboard() -> ReplyKeyboardMarkup:
    """Homework sub-menu."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 مشاهده تکالیف"), KeyboardButton(text="➕ افزودن تکلیف")],
            [KeyboardButton(text="✏️ ویرایش تکلیف"), KeyboardButton(text="🗑 حذف تکلیف")],
            [KeyboardButton(text="📌 تکالیف امروز"), KeyboardButton(text="📆 تکالیف این هفته")],
            [KeyboardButton(text="🔙 بازگشت به منو")],
        ],
        resize_keyboard=True,
    )


def exams_menu_keyboard() -> ReplyKeyboardMarkup:
    """Exams sub-menu."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 مشاهده امتحانات"), KeyboardButton(text="➕ افزودن امتحان")],
            [KeyboardButton(text="✏️ ویرایش امتحان"), KeyboardButton(text="🗑 حذف امتحان")],
            [KeyboardButton(text="🔙 بازگشت به منو")],
        ],
        resize_keyboard=True,
    )


def settings_menu_keyboard() -> ReplyKeyboardMarkup:
    """Settings sub-menu."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🌐 تغییر منطقه زمانی")],
            [KeyboardButton(text="⏰ زمان یادآوری پیش‌فرض")],
            [KeyboardButton(text="📤 خروجی داده‌ها"), KeyboardButton(text="📥 ورودی داده‌ها")],
            [KeyboardButton(text="🗑 حذف همه داده‌ها")],
            [KeyboardButton(text="🔙 بازگشت به منو")],
        ],
        resize_keyboard=True,
    )


def back_keyboard() -> ReplyKeyboardMarkup:
    """Single back button."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🔙 بازگشت")]],
        resize_keyboard=True,
    )


def cancel_keyboard() -> ReplyKeyboardMarkup:
    """Single cancel button for FSM flows."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ انصراف")]],
        resize_keyboard=True,
    )
