"""
Repository for Exam model.
"""
from __future__ import annotations

from datetime import date
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.exam import Exam
from .base import BaseRepository


class ExamRepository(BaseRepository[Exam]):
    model = Exam

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_user_exams(self, user_id: int) -> List[Exam]:
        """Return all exams for a user with course loaded, ordered by date."""
        stmt = (
            select(Exam)
            .where(Exam.user_id == user_id)
            .options(selectinload(Exam.course))
            .order_by(Exam.exam_date)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_user_exam(self, user_id: int, exam_id: int) -> Optional[Exam]:
        """Return an exam only if it belongs to the given user."""
        stmt = (
            select(Exam)
            .where(Exam.id == exam_id, Exam.user_id == user_id)
            .options(selectinload(Exam.course))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_upcoming(self, user_id: int, from_date: date) -> List[Exam]:
        """Return future exams from a given date."""
        stmt = (
            select(Exam)
            .where(Exam.user_id == user_id, Exam.exam_date >= from_date)
            .options(selectinload(Exam.course))
            .order_by(Exam.exam_date)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_on_date(self, due_date: date) -> List[Exam]:
        """Return all exams on a specific date (for reminders, all users)."""
        stmt = (
            select(Exam)
            .where(Exam.exam_date == due_date)
            .options(selectinload(Exam.course))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
