"""
Global error-handling middleware.
Catches all unhandled exceptions, logs them, and returns a friendly Persian message.
"""
from __future__ import annotations

import traceback
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery

from app.utils import get_logger

logger = get_logger(__name__)


class ErrorMiddleware(BaseMiddleware):
    """
    Wraps every update handler in a try/except to prevent bot crashes.
    Logs the full traceback and sends a generic error message to the user.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        try:
            return await handler(event, data)
        except Exception as exc:
            logger.error(
                "Unhandled exception in handler:\n%s",
                traceback.format_exc(),
            )
            error_text = (
                "⚠️ خطایی رخ داد. لطفاً دوباره تلاش کنید یا /start را بزنید."
            )
            try:
                if isinstance(event, Message):
                    await event.answer(error_text)
                elif isinstance(event, CallbackQuery):
                    await event.answer(error_text, show_alert=True)
            except Exception:
                pass  # Best-effort; never let the error handler itself crash
