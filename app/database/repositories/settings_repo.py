"""
Repositories for UserSettings and ReminderLog models.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.settings import UserSettings
from app.database.models.reminder_log import ReminderLog
from .base import BaseRepository


class SettingsRepository(BaseRepository[UserSettings]):
    model = UserSettings

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_or_create_for_user(self, user_id: int) -> UserSettings:
        """Return settings for the user, creating defaults if absent."""
        stmt = select(UserSettings).where(UserSettings.user_id == user_id)
        result = await self.session.execute(stmt)
        settings = result.scalar_one_or_none()
        if settings is None:
            settings = await self.create(user_id=user_id)
        return settings

    async def get_for_user(self, user_id: int) -> Optional[UserSettings]:
        """Return settings or None."""
        stmt = select(UserSettings).where(UserSettings.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class ReminderLogRepository(BaseRepository[ReminderLog]):
    model = ReminderLog

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def already_sent(
        self,
        user_id: int,
        entity_type: str,
        entity_id: int,
        offset_hours: int,
    ) -> bool:
        """Return True if this specific reminder was already dispatched."""
        stmt = select(ReminderLog).where(
            ReminderLog.user_id == user_id,
            ReminderLog.entity_type == entity_type,
            ReminderLog.entity_id == entity_id,
            ReminderLog.offset_hours == offset_hours,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def log(
        self,
        user_id: int,
        entity_type: str,
        entity_id: int,
        offset_hours: int,
    ) -> ReminderLog:
        """Record that a reminder was sent."""
        return await self.create(
            user_id=user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            offset_hours=offset_hours,
        )
