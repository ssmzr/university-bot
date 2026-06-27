"""
Repository for Homework model.
"""
from __future__ import annotations

from datetime import date
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.homework import Homework
from .base import BaseRepository


class HomeworkRepository(BaseRepository[Homework]):
    model = Homework

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_user_homeworks(self, user_id: int) -> List[Homework]:
        """Return all homeworks for a user with course loaded, ordered by due date."""
        stmt = (
            select(Homework)
            .where(Homework.user_id == user_id)
            .options(selectinload(Homework.course))
            .order_by(Homework.due_date)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_user_homework(self, user_id: int, hw_id: int) -> Optional[Homework]:
        """Return a homework only if it belongs to the given user."""
        stmt = (
            select(Homework)
            .where(Homework.id == hw_id, Homework.user_id == user_id)
            .options(selectinload(Homework.course))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_pending(self, user_id: int) -> List[Homework]:
        """Return all pending (not completed) homeworks for a user."""
        stmt = (
            select(Homework)
            .where(Homework.user_id == user_id, Homework.status == "pending")
            .options(selectinload(Homework.course))
            .order_by(Homework.due_date)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_today(self, user_id: int, today: date) -> List[Homework]:
        """Return homeworks due today."""
        stmt = (
            select(Homework)
            .where(Homework.user_id == user_id, Homework.due_date == today)
            .options(selectinload(Homework.course))
            .order_by(Homework.due_date)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_this_week(self, user_id: int, start: date, end: date) -> List[Homework]:
        """Return homeworks due within [start, end] inclusive."""
        stmt = (
            select(Homework)
            .where(
                Homework.user_id == user_id,
                Homework.due_date >= start,
                Homework.due_date <= end,
            )
            .options(selectinload(Homework.course))
            .order_by(Homework.due_date)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_upcoming_for_reminder(
        self, due_date: date
    ) -> List[Homework]:
        """Return all pending homeworks due on a specific date across all users."""
        stmt = (
            select(Homework)
            .where(Homework.due_date == due_date, Homework.status == "pending")
            .options(selectinload(Homework.course))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def mark_completed(self, user_id: int, hw_id: int) -> Optional[Homework]:
        """Mark a homework as completed."""
        hw = await self.get_user_homework(user_id, hw_id)
        if hw:
            hw.status = "completed"
            await self.session.flush()
        return hw
