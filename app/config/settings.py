"""
Application configuration loaded from environment variables.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List

from dotenv import load_dotenv

load_dotenv()


@dataclass
class DatabaseConfig:
    """PostgreSQL database configuration."""
    url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", ""))
    sync_url: str = field(default_factory=lambda: os.getenv("DATABASE_SYNC_URL", ""))

    def __post_init__(self) -> None:
        if not self.url:
            raise ValueError("DATABASE_URL environment variable is required")


@dataclass
class BotConfig:
    """Telegram bot configuration."""
    token: str = field(default_factory=lambda: os.getenv("BOT_TOKEN", ""))
    admin_ids: List[int] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.token:
            raise ValueError("BOT_TOKEN environment variable is required")
        raw = os.getenv("ADMIN_IDS", "")
        if raw:
            self.admin_ids = [int(x.strip()) for x in raw.split(",") if x.strip().isdigit()]


@dataclass
class AppConfig:
    """Top-level application configuration."""
    debug: bool = field(default_factory=lambda: os.getenv("DEBUG", "false").lower() == "true")
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    timezone: str = field(default_factory=lambda: os.getenv("TIMEZONE", "Asia/Tehran"))
    redis_url: str = field(default_factory=lambda: os.getenv("REDIS_URL", ""))
    bot: BotConfig = field(default_factory=BotConfig)
    db: DatabaseConfig = field(default_factory=DatabaseConfig)


# Singleton config instance
config = AppConfig()
