"""
Repository for User model operations.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.user import User
from .base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_or_create(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
    ) -> tuple[User, bool]:
        """
        Fetch existing user or create a new one.

        Returns:
            (user, created) where created is True for new records.
        """
        user = await self.session.get(User, telegram_id)
        if user:
            # Update mutable fields in case they changed
            user.username = username
            user.first_name = first_name
            user.last_name = last_name
            await self.session.flush()
            return user, False

        user = User(
            id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
        )
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user, True

    async def get_all_active_ids(self) -> list[int]:
        """Return all active user Telegram IDs (for scheduled broadcasts)."""
        stmt = select(User.id).where(User.is_active == True)  # noqa: E712
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
