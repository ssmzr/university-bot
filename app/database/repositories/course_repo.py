"""
Repository for Course model.
"""
from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.course import Course
from .base import BaseRepository


class CourseRepository(BaseRepository[Course]):
    model = Course

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_user_courses(self, user_id: int) -> List[Course]:
        """Return all courses belonging to a user, ordered by name."""
        stmt = (
            select(Course)
            .where(Course.user_id == user_id)
            .order_by(Course.name)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_name(self, user_id: int, name: str) -> Optional[Course]:
        """Check for duplicate course name within a user's courses."""
        stmt = select(Course).where(
            Course.user_id == user_id,
            Course.name == name,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_course(self, user_id: int, course_id: int) -> Optional[Course]:
        """Return a course only if it belongs to the given user."""
        stmt = select(Course).where(
            Course.id == course_id,
            Course.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def total_units(self, user_id: int) -> int:
        """Sum of all units for a user's courses."""
        courses = await self.get_user_courses(user_id)
        return sum(c.units for c in courses)
