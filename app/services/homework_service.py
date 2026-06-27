"""
Business logic for homework management.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.homework import Homework
from app.database.repositories.homework_repo import HomeworkRepository
from app.utils.constants import (
    PRIORITY_LOW, PRIORITY_MEDIUM, PRIORITY_HIGH,
    PRIORITY_DISPLAY, PRIORITY_EMOJI,
    STATUS_DISPLAY, STATUS_PENDING,
    MAX_DESCRIPTION_LEN,
)
from app.utils.jalali import (
    format_jalali, to_gregorian, validate_jalali_date, today_tehran
)

VALID_PRIORITIES = [PRIORITY_LOW, PRIORITY_MEDIUM, PRIORITY_HIGH]


class HomeworkService:
    """Encapsulates all homework business rules."""

    def __init__(self, session: AsyncSession) -> None:
        self.repo = HomeworkRepository(session)

    async def list_homeworks(self, user_id: int) -> List[Homework]:
        """Return all homeworks for a user."""
        return await self.repo.get_user_homeworks(user_id)

    async def get_homework(self, user_id: int, hw_id: int) -> Optional[Homework]:
        """Return a single homework owned by the user."""
        return await self.repo.get_user_homework(user_id, hw_id)

    async def add_homework(
        self,
        user_id: int,
        course_id: int,
        priority: str,
        jalali_year: int,
        jalali_month: int,
        jalali_day: int,
        description: str,
    ) -> Tuple[Optional[Homework], str]:
        """Validate and create a new homework entry."""
        # Validate description
        description = description.strip()
        if not description:
            return None, "❌ توضیحات نمی‌تواند خالی باشد."
        if len(description) > MAX_DESCRIPTION_LEN:
            return None, f"❌ توضیحات نباید بیشتر از {MAX_DESCRIPTION_LEN} کاراکتر باشد."

        # Validate priority
        if priority not in VALID_PRIORITIES:
            return None, "❌ اولویت نامعتبر است."

        # Validate date
        valid, err = validate_jalali_date(jalali_year, jalali_month, jalali_day)
        if not valid:
            return None, err

        due_date = to_gregorian(jalali_year, jalali_month, jalali_day)

        hw = await self.repo.create(
            user_id=user_id,
            course_id=course_id,
            priority=priority,
            due_date=due_date,
            description=description,
            status=STATUS_PENDING,
        )
        return hw, ""

    async def edit_description(
        self, user_id: int, hw_id: int, new_desc: str
    ) -> Tuple[Optional[Homework], str]:
        """Update description of a homework."""
        new_desc = new_desc.strip()
        if not new_desc:
            return None, "❌ توضیحات نمی‌تواند خالی باشد."
        if len(new_desc) > MAX_DESCRIPTION_LEN:
            return None, f"❌ توضیحات نباید بیشتر از {MAX_DESCRIPTION_LEN} کاراکتر باشد."

        hw = await self.repo.get_user_homework(user_id, hw_id)
        if not hw:
            return None, "❌ تکلیف یافت نشد."

        updated = await self.repo.update(hw_id, description=new_desc)
        return updated, ""

    async def edit_date(
        self,
        user_id: int,
        hw_id: int,
        jalali_year: int,
        jalali_month: int,
        jalali_day: int,
    ) -> Tuple[Optional[Homework], str]:
        """Update due date of a homework."""
        valid, err = validate_jalali_date(jalali_year, jalali_month, jalali_day)
        if not valid:
            return None, err

        hw = await self.repo.get_user_homework(user_id, hw_id)
        if not hw:
            return None, "❌ تکلیف یافت نشد."

        due_date = to_gregorian(jalali_year, jalali_month, jalali_day)
        updated = await self.repo.update(hw_id, due_date=due_date)
        return updated, ""

    async def edit_priority(
        self, user_id: int, hw_id: int, new_priority: str
    ) -> Tuple[Optional[Homework], str]:
        """Update priority of a homework."""
        if new_priority not in VALID_PRIORITIES:
            return None, "❌ اولویت نامعتبر است."

        hw = await self.repo.get_user_homework(user_id, hw_id)
        if not hw:
            return None, "❌ تکلیف یافت نشد."

        updated = await self.repo.update(hw_id, priority=new_priority)
        return updated, ""

    async def delete_homework(
        self, user_id: int, hw_id: int
    ) -> Tuple[bool, str]:
        """Delete a homework owned by the user."""
        hw = await self.repo.get_user_homework(user_id, hw_id)
        if not hw:
            return False, "❌ تکلیف یافت نشد."
        await self.repo.delete_by_id(hw_id)
        return True, ""

    async def mark_completed(
        self, user_id: int, hw_id: int
    ) -> Tuple[Optional[Homework], str]:
        """Mark homework as completed."""
        hw = await self.repo.mark_completed(user_id, hw_id)
        if not hw:
            return None, "❌ تکلیف یافت نشد."
        return hw, ""

    async def get_today(self, user_id: int) -> List[Homework]:
        """Return homeworks due today."""
        return await self.repo.get_today(user_id, today_tehran())

    async def get_this_week(self, user_id: int) -> List[Homework]:
        """Return homeworks due in the next 7 days."""
        today = today_tehran()
        end = today + timedelta(days=6)
        return await self.repo.get_this_week(user_id, today, end)

    async def get_pending_count(self, user_id: int) -> int:
        """Return count of pending homeworks."""
        pending = await self.repo.get_pending(user_id)
        return len(pending)

    async def get_completed_count(self, user_id: int) -> int:
        """Return count of completed homeworks."""
        all_hw = await self.repo.get_user_homeworks(user_id)
        return sum(1 for h in all_hw if h.status == "completed")

    @staticmethod
    def format_homework(hw: Homework) -> str:
        """Format a homework entry as a readable string."""
        status_icon = "✅" if hw.status == "completed" else "⏳"
        priority_icon = PRIORITY_EMOJI.get(hw.priority, "")
        date_str = format_jalali(hw.due_date)
        course_name = hw.course.name if hw.course else "نامشخص"
        return (
            f"{status_icon} *{course_name}*\n"
            f"{priority_icon} {PRIORITY_DISPLAY.get(hw.priority, '')}\n"
            f"📅 {date_str}\n"
            f"📝 {hw.description}"
        )
