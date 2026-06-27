"""
Import all ORM models here so SQLAlchemy metadata and Alembic can discover them.
"""
from .user import User
from .course import Course
from .schedule import Schedule
from .homework import Homework
from .exam import Exam
from .settings import UserSettings
from .reminder_log import ReminderLog

__all__ = [
    "User",
    "Course",
    "Schedule",
    "Homework",
    "Exam",
    "UserSettings",
    "ReminderLog",
]
