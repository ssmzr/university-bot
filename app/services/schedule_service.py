"""
Business logic for weekly schedule management.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.schedule import Schedule
from app.database.repositories.schedule_repo import ScheduleRepository
from app.utils.constants import (
    TIME_SLOTS, WEEKDAYS, WEEKDAY_NUMBER_TO_NAME,
    VALID_WEEKDAY_NUMBERS, MAX_LOCATION_LEN, NO_CLASS,
)
from app.utils.jalali import get_tehran_weekday, get_tomorrow_tehran


# Map Python weekday int → schedule weekday index (0=Sat)
PYTHON_WEEKDAY_TO_SCHED: Dict[int, int] = {5: 0, 6: 1, 0: 2, 1: 3, 2: 4}
SCHED_TO_PYTHON_WEEKDAY: Dict[int, int] = {v: k for k, v in PYTHON_WEEKDAY_TO_SCHED.items()}


class ScheduleService:
    """Encapsulates schedule business rules."""

    def __init__(self, session: AsyncSession) -> None:
        self.repo = ScheduleRepository(session)

    async def get_all_schedules(self, user_id: int) -> List[Schedule]:
        """Return full week schedule for a user."""
        return await self.repo.get_user_schedules(user_id)

    async def get_today_schedule(self, user_id: int) -> Tuple[str, List[Schedule]]:
        """
        Return today's day name and schedule entries.

        Returns:
            (day_name, schedules). day_name is empty string on holidays.
        """
        py_wd = get_tehran_weekday()
        if py_wd not in PYTHON_WEEKDAY_TO_SCHED:
            return "", []
        sched_idx = PYTHON_WEEKDAY_TO_SCHED[py_wd]
        slots = await self.repo.get_by_weekday(user_id, sched_idx)
        return WEEKDAYS[sched_idx], slots

    async def get_tomorrow_schedule(self, user_id: int) -> Tuple[str, List[Schedule]]:
        """
        Return tomorrow's day name and schedule entries.

        Returns:
            (day_name, schedules). day_name is empty string on holidays.
        """
        py_wd = get_tomorrow_tehran().weekday()
        if py_wd not in PYTHON_WEEKDAY_TO_SCHED:
            return "", []
        sched_idx = PYTHON_WEEKDAY_TO_SCHED[py_wd]
        slots = await self.repo.get_by_weekday(user_id, sched_idx)
        return WEEKDAYS[sched_idx], slots

    async def get_weekday_schedule(
        self, user_id: int, weekday_idx: int
    ) -> List[Schedule]:
        """Return schedule for a specific weekday index (0=Sat)."""
        return await self.repo.get_by_weekday(user_id, weekday_idx)

    async def save_slot(
        self,
        user_id: int,
        weekday_idx: int,
        slot_idx: int,
        course_id: Optional[int],
        location: Optional[str],
    ) -> Tuple[bool, str]:
        """
        Save a single schedule slot.

        Args:
            course_id: None means 'No Class'.
            location: Required when course_id is provided.
        """
        if slot_idx < 0 or slot_idx >= len(TIME_SLOTS):
            return False, "❌ ایندکس بازه زمانی نامعتبر است."
        if weekday_idx < 0 or weekday_idx >= len(WEEKDAYS):
            return False, "❌ روز هفته نامعتبر است."
        if location and len(location) > MAX_LOCATION_LEN:
            return False, f"❌ مکان نباید بیشتر از {MAX_LOCATION_LEN} کاراکتر باشد."

        time_slot = TIME_SLOTS[slot_idx]
        await self.repo.upsert_slot(
            user_id=user_id,
            weekday=weekday_idx,
            time_slot=time_slot,
            course_id=course_id,
            location=location,
        )
        return True, ""

    async def delete_all(self, user_id: int) -> None:
        """Remove all schedule entries for a user."""
        await self.repo.delete_user_schedules(user_id)

    async def get_today_for_broadcast(self, user_id: int) -> List[Schedule]:
        """Used by the daily scheduler to fetch today's classes."""
        _, slots = await self.get_today_schedule(user_id)
        # Only return slots that actually have a course
        return [s for s in slots if s.course_id is not None]

    @staticmethod
    def format_schedule_text(day_name: str, slots: List[Schedule]) -> str:
        """Build a human-readable schedule message."""
        if not slots or all(s.course_id is None for s in slots):
            return f"📅 *{day_name}*\n\nکلاسی برای این روز ثبت نشده است."

        lines = [f"📅 *{day_name}*\n"]
        for s in slots:
            if s.course_id is None:
                continue
            course_name = s.course.name if s.course else "نامشخص"
            location = f" | 📍 {s.location}" if s.location else ""
            lines.append(f"🕐 {s.time_slot}\n📚 {course_name}{location}")
        return "\n\n".join(lines)

    @staticmethod
    def format_weekly_text(all_slots: List[Schedule]) -> str:
        """Build the full weekly schedule as a text message."""
        from collections import defaultdict
        by_day: Dict[int, List[Schedule]] = defaultdict(list)
        for s in all_slots:
            by_day[s.weekday].append(s)

        parts = []
        for day_idx, day_name in enumerate(WEEKDAYS):
            day_slots = sorted(by_day.get(day_idx, []), key=lambda x: x.time_slot)
            active = [s for s in day_slots if s.course_id is not None]
            if not active:
                parts.append(f"📅 *{day_name}*\n— بدون کلاس")
            else:
                lines = [f"📅 *{day_name}*"]
                for s in active:
                    course_name = s.course.name if s.course else "نامشخص"
                    loc = f" | 📍 {s.location}" if s.location else ""
                    lines.append(f"  🕐 {s.time_slot} — {course_name}{loc}")
                parts.append("\n".join(lines))

        return "\n\n".join(parts) if parts else "برنامه هفتگی خالی است."
