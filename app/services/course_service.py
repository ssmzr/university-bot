"""
Business logic for course management.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.course import Course
from app.database.repositories.course_repo import CourseRepository
from app.utils.constants import VALID_UNITS, MAX_COURSE_NAME_LEN


class CourseService:
    """Encapsulates all business rules for courses."""

    def __init__(self, session: AsyncSession) -> None:
        self.repo = CourseRepository(session)

    async def list_courses(self, user_id: int) -> List[Course]:
        """Return all courses for a user."""
        return await self.repo.get_user_courses(user_id)

    async def add_course(
        self, user_id: int, name: str, units: int
    ) -> Tuple[Optional[Course], str]:
        """
        Validate and create a new course.

        Returns:
            (Course, "") on success, (None, error_message) on failure.
        """
        name = name.strip()
        err = self._validate_name(name)
        if err:
            return None, err
        err = self._validate_units(units)
        if err:
            return None, err

        # Duplicate check
        existing = await self.repo.get_by_name(user_id, name)
        if existing:
            return None, f"⚠️ درس «{name}» قبلاً ثبت شده است."

        course = await self.repo.create(user_id=user_id, name=name, units=units)
        return course, ""

    async def edit_course_name(
        self, user_id: int, course_id: int, new_name: str
    ) -> Tuple[Optional[Course], str]:
        """Rename a course after validation."""
        new_name = new_name.strip()
        err = self._validate_name(new_name)
        if err:
            return None, err

        existing = await self.repo.get_by_name(user_id, new_name)
        if existing and existing.id != course_id:
            return None, f"⚠️ درس «{new_name}» قبلاً ثبت شده است."

        course = await self.repo.get_user_course(user_id, course_id)
        if not course:
            return None, "❌ درس یافت نشد."

        updated = await self.repo.update(course_id, name=new_name)
        return updated, ""

    async def edit_course_units(
        self, user_id: int, course_id: int, new_units: int
    ) -> Tuple[Optional[Course], str]:
        """Change course units after validation."""
        err = self._validate_units(new_units)
        if err:
            return None, err

        course = await self.repo.get_user_course(user_id, course_id)
        if not course:
            return None, "❌ درس یافت نشد."

        updated = await self.repo.update(course_id, units=new_units)
        return updated, ""

    async def delete_course(
        self, user_id: int, course_id: int
    ) -> Tuple[bool, str]:
        """Delete a course owned by the user."""
        course = await self.repo.get_user_course(user_id, course_id)
        if not course:
            return False, "❌ درس یافت نشد."
        await self.repo.delete_by_id(course_id)
        return True, ""

    async def get_course(self, user_id: int, course_id: int) -> Optional[Course]:
        """Return a course owned by the user."""
        return await self.repo.get_user_course(user_id, course_id)

    async def total_units(self, user_id: int) -> int:
        """Return sum of all course units."""
        return await self.repo.total_units(user_id)

    # ── Validators ────────────────────────────────────────────────────────────

    @staticmethod
    def _validate_name(name: str) -> str:
        if not name:
            return "❌ نام درس نمی‌تواند خالی باشد."
        if len(name) > MAX_COURSE_NAME_LEN:
            return f"❌ نام درس نباید بیشتر از {MAX_COURSE_NAME_LEN} کاراکتر باشد."
        return ""

    @staticmethod
    def _validate_units(units: int) -> str:
        if units not in VALID_UNITS:
            return f"❌ واحد باید یکی از مقادیر {VALID_UNITS} باشد."
        return ""
