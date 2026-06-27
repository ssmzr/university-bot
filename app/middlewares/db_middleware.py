"""
Middleware that injects an AsyncSession into every handler's data dict.
"""
from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from app.database.connection import AsyncSessionFactory


class DatabaseMiddleware(BaseMiddleware):
    """
    Opens a new SQLAlchemy AsyncSession per update, commits on success,
    rolls back on exception, and always closes the session.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        async with AsyncSessionFactory() as session:
            data["session"] = session
            try:
                result = await handler(event, data)
                await session.commit()
                return result
            except Exception:
                await session.rollback()
                raise
