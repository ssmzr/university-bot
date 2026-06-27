"""
Application-wide constants. No magic strings elsewhere.
"""
from __future__ import annotations

# ── Weekdays ──────────────────────────────────────────────────────────────────
WEEKDAYS: list[str] = [
    "شنبه",
    "یکشنبه",
    "دوشنبه",
    "سه‌شنبه",
    "چهارشنبه",
]

# Python weekday numbers that map to valid study days
# Saturday=5, Sunday=6, Monday=0, Tuesday=1, Wednesday=2
VALID_WEEKDAY_NUMBERS: list[int] = [5, 6, 0, 1, 2]

WEEKDAY_NUMBER_TO_NAME: dict[int, str] = {
    5: "شنبه",
    6: "یکشنبه",
    0: "دوشنبه",
    1: "سه‌شنبه",
    2: "چهارشنبه",
}

WEEKDAY_NAME_TO_NUMBER: dict[str, int] = {v: k for k, v in WEEKDAY_NUMBER_TO_NAME.items()}

# ── Time Slots ────────────────────────────────────────────────────────────────
TIME_SLOTS: list[str] = [
    "08:00-10:00",
    "10:00-12:00",
    "12:00-14:00",
    "14:00-16:00",
    "16:00-18:00",
]

# ── Course Units ──────────────────────────────────────────────────────────────
VALID_UNITS: list[int] = [1, 2, 3, 4]

# ── Priority ──────────────────────────────────────────────────────────────────
PRIORITY_LOW = "low"
PRIORITY_MEDIUM = "medium"
PRIORITY_HIGH = "high"

PRIORITY_DISPLAY: dict[str, str] = {
    PRIORITY_LOW: "🟢 کم",
    PRIORITY_MEDIUM: "🟡 متوسط",
    PRIORITY_HIGH: "🔴 زیاد",
}

PRIORITY_EMOJI: dict[str, str] = {
    PRIORITY_LOW: "🟢",
    PRIORITY_MEDIUM: "🟡",
    PRIORITY_HIGH: "🔴",
}

# ── Homework Status ───────────────────────────────────────────────────────────
STATUS_PENDING = "pending"
STATUS_COMPLETED = "completed"

STATUS_DISPLAY: dict[str, str] = {
    STATUS_PENDING: "⏳ در انتظار",
    STATUS_COMPLETED: "✅ تکمیل شده",
}

# ── Validation Limits ─────────────────────────────────────────────────────────
MAX_COURSE_NAME_LEN = 100
MAX_DESCRIPTION_LEN = 1000
MAX_LOCATION_LEN = 200

# ── No-Class Placeholder ──────────────────────────────────────────────────────
NO_CLASS = "no_class"
NO_CLASS_DISPLAY = "بدون کلاس"

# ── Default Reminder Minutes ──────────────────────────────────────────────────
HOMEWORK_REMINDER_OFFSETS_HOURS: list[int] = [24, 12, 3]
EXAM_REMINDER_OFFSETS_HOURS: list[int] = [7 * 24, 3 * 24, 24, 3]

# ── Daily Message Time ────────────────────────────────────────────────────────
DAILY_MESSAGE_HOUR = 7
DAILY_MESSAGE_MINUTE = 0

# ── Jalali Month Names ────────────────────────────────────────────────────────
JALALI_MONTHS: dict[int, str] = {
    1: "فروردین",
    2: "اردیبهشت",
    3: "خرداد",
    4: "تیر",
    5: "مرداد",
    6: "شهریور",
    7: "مهر",
    8: "آبان",
    9: "آذر",
    10: "دی",
    11: "بهمن",
    12: "اسفند",
}

# ── Menu Texts ────────────────────────────────────────────────────────────────
MENU_COURSES = "📚 دروس"
MENU_CLASSES = "🗓 کلاس‌ها"
MENU_HOMEWORK = "📝 تکالیف"
MENU_EXAMS = "📖 امتحانات"
MENU_DASHBOARD = "📊 داشبورد"
MENU_SETTINGS = "⚙ تنظیمات"
