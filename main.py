"""
University Assistant Bot – entry point.

Bootstraps:
    - Logging
    - SQLAlchemy engine
    - Aiogram Bot + Dispatcher
    - Middlewares
    - Routers
    - APScheduler
    - Long-polling
"""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import config
from app.database.connection import AsyncSessionFactory, engine
from app.database.models import (  # noqa: F401 – ensure models are imported for Alembic
    User, Course, Schedule, Homework, Exam, UserSettings, ReminderLog,
)
from app.handlers import setup_routers
from app.middlewares import ErrorMiddleware, DatabaseMiddleware
from app.scheduler import init_scheduler
from app.utils.logging_setup import setup_logging

logger = logging.getLogger(__name__)


async def on_startup(bot: Bot) -> None:
    """Actions to perform when the bot starts."""
    me = await bot.get_me()
    logger.info("Bot started: @%s (id=%s)", me.username, me.id)


async def on_shutdown(bot: Bot) -> None:
    """Actions to perform when the bot shuts down."""
    logger.info("Bot is shutting down …")
    await bot.session.close()


async def main() -> None:
    """Bootstrap and run the bot."""
    # ── Logging ──────────────────────────────────────────────────────────────
    setup_logging(level=config.log_level)
    logger.info("Starting University Assistant Bot …")

    # ── Bot & Dispatcher ──────────────────────────────────────────────────────
    bot = Bot(
        token=config.bot.token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # ── Middlewares ───────────────────────────────────────────────────────────
    # Error middleware wraps everything – register first
    dp.update.outer_middleware(ErrorMiddleware())
    # DB session middleware injects `session` into handler data
    dp.update.middleware(DatabaseMiddleware())

    # ── Routers ───────────────────────────────────────────────────────────────
    setup_routers(dp)

    # ── Scheduler ─────────────────────────────────────────────────────────────
    scheduler = init_scheduler(bot, AsyncSessionFactory)
    scheduler.start()
    logger.info("Scheduler started with %d jobs.", len(scheduler.get_jobs()))

    # ── Lifecycle hooks ───────────────────────────────────────────────────────
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # ── Start polling ─────────────────────────────────────────────────────────
    try:
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types(),
            drop_pending_updates=True,
        )
    finally:
        scheduler.shutdown(wait=False)
        await engine.dispose()
        logger.info("Engine disposed. Bye!")


if __name__ == "__main__":
    asyncio.run(main())
