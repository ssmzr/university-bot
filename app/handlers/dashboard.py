"""
Handler for the Dashboard section.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.reply import main_menu_keyboard
from app.services.user_service import DashboardService
from app.utils.constants import MENU_DASHBOARD

router = Router(name="dashboard")


@router.message(F.text == MENU_DASHBOARD)
async def show_dashboard(message: Message, session: AsyncSession) -> None:
    """Display aggregated statistics for the user."""
    svc = DashboardService(session)
    data = await svc.get_summary(message.from_user.id)
    text = svc.format_dashboard(data)
    await message.answer(text, parse_mode="Markdown")
