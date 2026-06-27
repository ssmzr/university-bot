"""
Handlers for /start command and main menu navigation.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.reply import (
    main_menu_keyboard, courses_menu_keyboard, classes_menu_keyboard,
    homework_menu_keyboard, exams_menu_keyboard, settings_menu_keyboard,
)
from app.services.user_service import UserService
from app.utils.constants import (
    MENU_COURSES, MENU_CLASSES, MENU_HOMEWORK,
    MENU_EXAMS, MENU_DASHBOARD, MENU_SETTINGS,
)

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession, state: FSMContext) -> None:
    """Register/update user and show main menu."""
    await state.clear()

    svc = UserService(session)
    user, created = await svc.register_or_update(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
    )

    name = message.from_user.first_name or "کاربر"
    if created:
        text = (
            f"👋 سلام {name}!\n\n"
            "به ربات دستیار دانشگاه خوش آمدید.\n"
            "از منوی زیر یک گزینه را انتخاب کنید:"
        )
    else:
        text = f"👋 سلام {name}! به منوی اصلی برگشتید:"

    await message.answer(text, reply_markup=main_menu_keyboard())


@router.message(F.text == "🔙 بازگشت به منو")
async def back_to_main(message: Message, state: FSMContext) -> None:
    """Return to main menu and clear any active FSM state."""
    await state.clear()
    await message.answer("منوی اصلی:", reply_markup=main_menu_keyboard())


# ── Sub-menu entry points ─────────────────────────────────────────────────────

@router.message(F.text == MENU_COURSES)
async def menu_courses(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("📚 بخش دروس:", reply_markup=courses_menu_keyboard())


@router.message(F.text == MENU_CLASSES)
async def menu_classes(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("🗓 بخش کلاس‌ها:", reply_markup=classes_menu_keyboard())


@router.message(F.text == MENU_HOMEWORK)
async def menu_homework(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("📝 بخش تکالیف:", reply_markup=homework_menu_keyboard())


@router.message(F.text == MENU_EXAMS)
async def menu_exams(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("📖 بخش امتحانات:", reply_markup=exams_menu_keyboard())


@router.message(F.text == MENU_SETTINGS)
async def menu_settings(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("⚙ تنظیمات:", reply_markup=settings_menu_keyboard())
