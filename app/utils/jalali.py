"""
Utility functions for Jalali (Persian) calendar operations.
"""
from __future__ import annotations

import jdatetime
import pytz
from datetime import date, datetime
from typing import Optional, Tuple

TEHRAN_TZ = pytz.timezone("Asia/Tehran")


def now_tehran() -> datetime:
    """Return current datetime in Tehran timezone."""
    return datetime.now(TEHRAN_TZ)


def today_tehran() -> date:
    """Return current date in Tehran timezone."""
    return now_tehran().date()


def to_jalali(gregorian_date: date) -> jdatetime.date:
    """Convert a Gregorian date to Jalali date."""
    return jdatetime.date.fromgregorian(date=gregorian_date)


def to_gregorian(jalali_year: int, jalali_month: int, jalali_day: int) -> date:
    """Convert Jalali date components to a Gregorian date."""
    jd = jdatetime.date(jalali_year, jalali_month, jalali_day)
    return jd.togregorian()


def format_jalali(gregorian_date: date) -> str:
    """Format a Gregorian date as a Jalali string YYYY/MM/DD."""
    jd = to_jalali(gregorian_date)
    return f"{jd.year}/{jd.month:02d}/{jd.day:02d}"


def validate_jalali_date(year: int, month: int, day: int) -> Tuple[bool, str]:
    """
    Validate a Jalali date.

    Returns:
        (True, "") if valid, (False, error_message) otherwise.
    """
    try:
        jdatetime.date(year, month, day)
        return True, ""
    except ValueError as e:
        return False, f"تاریخ نامعتبر است: {e}"


def parse_jalali_string(date_str: str) -> Optional[date]:
    """
    Parse a date string in format YYYY/MM/DD as a Gregorian date.
    Returns None if invalid.
    """
    try:
        parts = date_str.strip().split("/")
        if len(parts) != 3:
            return None
        year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
        valid, _ = validate_jalali_date(year, month, day)
        if not valid:
            return None
        return to_gregorian(year, month, day)
    except (ValueError, TypeError):
        return None


def get_tehran_weekday() -> int:
    """Return Python weekday integer for today in Tehran timezone (0=Mon … 6=Sun)."""
    return today_tehran().weekday()


def get_tomorrow_tehran() -> date:
    """Return tomorrow's date in Tehran timezone."""
    from datetime import timedelta
    return today_tehran() + timedelta(days=1)
