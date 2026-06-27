"""
Repository for Schedule model.
"""
from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.schedule import Schedule
from .base import BaseRepository


class ScheduleRepository(BaseRepository[Schedule]):
    model = Schedule

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_user_schedules(self, user_id: int) -> List[Schedule]:
        """Return all schedule slots for a user with course eagerly loaded."""
        stmt = (
            select(Schedule)
            .where(Schedule.user_id == user_id)
            .options(selectinload(Schedule.course))
            .order_by(Schedule.weekday, Schedule.time_slot)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_weekday(self, user_id: int, weekday: int) -> List[Schedule]:
        """
        Return schedules for a specific weekday.

        weekday: 0=Saturday … 4=Wednesday
        """
        stmt = (
            select(Schedule)
            .where(Schedule.user_id == user_id, Schedule.weekday == weekday)
            .options(selectinload(Schedule.course))
            .order_by(Schedule.time_slot)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_slot(
        self, user_id: int, weekday: int, time_slot: str
    ) -> Optional[Schedule]:
        """Return a specific time slot if it exists."""
        stmt = select(Schedule).where(
            Schedule.user_id == user_id,
            Schedule.weekday == weekday,
            Schedule.time_slot == time_slot,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def upsert_slot(
        self,
        user_id: int,
        weekday: int,
        time_slot: str,
        course_id: Optional[int],
        location: Optional[str],
    ) -> Schedule:
        """Create or update a single time slot."""
        existing = await self.get_slot(user_id, weekday, time_slot)
        if existing:
            existing.course_id = course_id
            existing.location = location
            await self.session.flush()
            return existing
        return await self.create(
            user_id=user_id,
            weekday=weekday,
            time_slot=time_slot,
            course_id=course_id,
            location=location,
        )

    async def delete_user_schedules(self, user_id: int) -> None:
        """Remove all schedule entries for a user."""
        stmt = delete(Schedule).where(Schedule.user_id == user_id)
        await self.session.execute(stmt)
