"""
Business logic for exam management.
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.exam import Exam
from app.database.repositories.exam_repo import ExamRepository
from app.utils.constants import (
    PRIORITY_LOW, PRIORITY_MEDIUM, PRIORITY_HIGH,
    PRIORITY_DISPLAY, PRIORITY_EMOJI,
    MAX_DESCRIPTION_LEN, MAX_LOCATION_LEN,
)
from app.utils.jalali import (
    format_jalali, to_gregorian, validate_jalali_date, today_tehran
)

VALID_PRIORITIES = [PRIORITY_LOW, PRIORITY_MEDIUM, PRIORITY_HIGH]
TIME_PATTERN = re.compile(r"^\d{2}:\d{2}$")


class ExamService:
    """Encapsulates all exam business rules."""

    def __init__(self, session: AsyncSession) -> None:
        self.repo = ExamRepository(session)

    async def list_exams(self, user_id: int) -> List[Exam]:
        """Return all exams for a user."""
        return await self.repo.get_user_exams(user_id)

    async def get_exam(self, user_id: int, exam_id: int) -> Optional[Exam]:
        """Return a single exam owned by the user."""
        return await self.repo.get_user_exam(user_id, exam_id)

    async def add_exam(
        self,
        user_id: int,
        course_id: int,
        priority: str,
        jalali_year: int,
        jalali_month: int,
        jalali_day: int,
        exam_time: Optional[str],
        location: Optional[str],
        description: Optional[str],
    ) -> Tuple[Optional[Exam], str]:
        """Validate and create a new exam entry."""
        if priority not in VALID_PRIORITIES:
            return None, "❌ اولویت نامعتبر است."

        valid, err = validate_jalali_date(jalali_year, jalali_month, jalali_day)
        if not valid:
            return None, err

        if exam_time:
            exam_time = exam_time.strip()
            if not TIME_PATTERN.match(exam_time):
                return None, "❌ فرمت ساعت نامعتبر است. لطفاً به صورت HH:MM وارد کنید."

        if location:
            location = location.strip()
            if len(location) > MAX_LOCATION_LEN:
                return None, f"❌ مکان نباید بیشتر از {MAX_LOCATION_LEN} کاراکتر باشد."

        if description:
            description = description.strip()
            if len(description) > MAX_DESCRIPTION_LEN:
                return None, f"❌ توضیحات نباید بیشتر از {MAX_DESCRIPTION_LEN} کاراکتر باشد."

        exam_date = to_gregorian(jalali_year, jalali_month, jalali_day)

        exam = await self.repo.create(
            user_id=user_id,
            course_id=course_id,
            priority=priority,
            exam_date=exam_date,
            exam_time=exam_time or None,
            location=location or None,
            description=description or None,
        )
        return exam, ""

    async def edit_date(
        self,
        user_id: int,
        exam_id: int,
        jalali_year: int,
        jalali_month: int,
        jalali_day: int,
    ) -> Tuple[Optional[Exam], str]:
        valid, err = validate_jalali_date(jalali_year, jalali_month, jalali_day)
        if not valid:
            return None, err
        exam = await self.repo.get_user_exam(user_id, exam_id)
        if not exam:
            return None, "❌ امتحان یافت نشد."
        exam_date = to_gregorian(jalali_year, jalali_month, jalali_day)
        updated = await self.repo.update(exam_id, exam_date=exam_date)
        return updated, ""

    async def edit_time(
        self, user_id: int, exam_id: int, new_time: str
    ) -> Tuple[Optional[Exam], str]:
        new_time = new_time.strip()
        if not TIME_PATTERN.match(new_time):
            return None, "❌ فرمت ساعت نامعتبر است."
        exam = await self.repo.get_user_exam(user_id, exam_id)
        if not exam:
            return None, "❌ امتحان یافت نشد."
        updated = await self.repo.update(exam_id, exam_time=new_time)
        return updated, ""

    async def edit_location(
        self, user_id: int, exam_id: int, new_location: str
    ) -> Tuple[Optional[Exam], str]:
        new_location = new_location.strip()
        if len(new_location) > MAX_LOCATION_LEN:
            return None, f"❌ مکان نباید بیشتر از {MAX_LOCATION_LEN} کاراکتر باشد."
        exam = await self.repo.get_user_exam(user_id, exam_id)
        if not exam:
            return None, "❌ امتحان یافت نشد."
        updated = await self.repo.update(exam_id, location=new_location)
        return updated, ""

    async def edit_description(
        self, user_id: int, exam_id: int, new_desc: str
    ) -> Tuple[Optional[Exam], str]:
        new_desc = new_desc.strip()
        if len(new_desc) > MAX_DESCRIPTION_LEN:
            return None, f"❌ توضیحات نباید بیشتر از {MAX_DESCRIPTION_LEN} کاراکتر باشد."
        exam = await self.repo.get_user_exam(user_id, exam_id)
        if not exam:
            return None, "❌ امتحان یافت نشد."
        updated = await self.repo.update(exam_id, description=new_desc)
        return updated, ""

    async def edit_priority(
        self, user_id: int, exam_id: int, new_priority: str
    ) -> Tuple[Optional[Exam], str]:
        if new_priority not in VALID_PRIORITIES:
            return None, "❌ اولویت نامعتبر است."
        exam = await self.repo.get_user_exam(user_id, exam_id)
        if not exam:
            return None, "❌ امتحان یافت نشد."
        updated = await self.repo.update(exam_id, priority=new_priority)
        return updated, ""

    async def delete_exam(
        self, user_id: int, exam_id: int
    ) -> Tuple[bool, str]:
        exam = await self.repo.get_user_exam(user_id, exam_id)
        if not exam:
            return False, "❌ امتحان یافت نشد."
        await self.repo.delete_by_id(exam_id)
        return True, ""

    async def get_upcoming_count(self, user_id: int) -> int:
        """Return count of upcoming exams (from today)."""
        exams = await self.repo.get_upcoming(user_id, today_tehran())
        return len(exams)

    @staticmethod
    def format_exam(exam: Exam) -> str:
        """Format an exam entry as a readable string."""
        priority_icon = PRIORITY_EMOJI.get(exam.priority, "")
        date_str = format_jalali(exam.exam_date)
        course_name = exam.course.name if exam.course else "نامشخص"
        time_str = f"\n⏰ {exam.exam_time}" if exam.exam_time else ""
        loc_str = f"\n📍 {exam.location}" if exam.location else ""
        desc_str = f"\n📝 {exam.description}" if exam.description else ""
        return (
            f"📖 *{course_name}*\n"
            f"{priority_icon} {PRIORITY_DISPLAY.get(exam.priority, '')}\n"
            f"📅 {date_str}{time_str}{loc_str}{desc_str}"
        )
