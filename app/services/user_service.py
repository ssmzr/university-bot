"""
User registration service and dashboard aggregation service.
"""
from __future__ import annotations

import json
from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.user import User
from app.database.repositories.user_repo import UserRepository
from app.database.repositories.course_repo import CourseRepository
from app.database.repositories.homework_repo import HomeworkRepository
from app.database.repositories.exam_repo import ExamRepository
from app.database.repositories.schedule_repo import ScheduleRepository
from app.database.repositories.settings_repo import SettingsRepository
from app.services.homework_service import HomeworkService
from app.services.exam_service import ExamService
from app.services.course_service import CourseService
from app.services.schedule_service import ScheduleService
from app.utils.jalali import today_tehran, get_tehran_weekday
from app.utils.constants import WEEKDAYS
from app.services.schedule_service import PYTHON_WEEKDAY_TO_SCHED


class UserService:
    """Handles user registration and retrieval."""

    def __init__(self, session: AsyncSession) -> None:
        self.repo = UserRepository(session)
        self.settings_repo = SettingsRepository(session)

    async def register_or_update(
        self,
        telegram_id: int,
        username: str | None,
        first_name: str | None,
        last_name: str | None,
    ) -> tuple[User, bool]:
        """Register a new user or update their Telegram info."""
        user, created = await self.repo.get_or_create(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
        )
        if created:
            # Create default settings
            await self.settings_repo.get_or_create_for_user(telegram_id)
        return user, created

    async def get_all_active_ids(self) -> list[int]:
        """Return all active user IDs for broadcasts."""
        return await self.repo.get_all_active_ids()

    async def delete_all_user_data(self, user_id: int) -> None:
        """Delete a user record (cascades to all owned data)."""
        user = await self.repo.get_by_id(user_id)
        if user:
            await self.repo.delete_by_id(user_id)


class DashboardService:
    """Aggregates data across multiple repositories for the dashboard."""

    def __init__(self, session: AsyncSession) -> None:
        self.course_svc = CourseService(session)
        self.hw_svc = HomeworkService(session)
        self.exam_svc = ExamService(session)
        self.schedule_svc = ScheduleService(session)

    async def get_summary(self, user_id: int) -> Dict[str, Any]:
        """Return a dictionary of dashboard statistics."""
        courses = await self.course_svc.list_courses(user_id)
        total_units = await self.course_svc.total_units(user_id)
        pending_hw = await self.hw_svc.get_pending_count(user_id)
        completed_hw = await self.hw_svc.get_completed_count(user_id)
        upcoming_exams = await self.exam_svc.get_upcoming_count(user_id)

        # Today's classes
        py_wd = get_tehran_weekday()
        today_classes: list = []
        if py_wd in PYTHON_WEEKDAY_TO_SCHED:
            sched_idx = PYTHON_WEEKDAY_TO_SCHED[py_wd]
            day_slots = await self.schedule_svc.get_weekday_schedule(user_id, sched_idx)
            today_classes = [s for s in day_slots if s.course_id is not None]

        return {
            "course_count": len(courses),
            "total_units": total_units,
            "pending_homework": pending_hw,
            "completed_homework": completed_hw,
            "upcoming_exams": upcoming_exams,
            "today_classes": len(today_classes),
        }

    @staticmethod
    def format_dashboard(data: Dict[str, Any]) -> str:
        """Format dashboard data as a readable message."""
        return (
            "📊 *داشبورد*\n\n"
            f"📚 تعداد دروس: *{data['course_count']}*\n"
            f"🔢 مجموع واحدها: *{data['total_units']}*\n\n"
            f"📝 تکالیف در انتظار: *{data['pending_homework']}*\n"
            f"✅ تکالیف تکمیل‌شده: *{data['completed_homework']}*\n\n"
            f"📖 امتحانات پیش‌رو: *{data['upcoming_exams']}*\n"
            f"🗓 کلاس‌های امروز: *{data['today_classes']}*"
        )


class ExportImportService:
    """Handles data export and import for a user."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.course_svc = CourseService(session)
        self.hw_svc = HomeworkService(session)
        self.exam_svc = ExamService(session)

    async def export_data(self, user_id: int) -> str:
        """Export all user data as a JSON string."""
        from app.utils.jalali import format_jalali

        courses = await self.course_svc.list_courses(user_id)
        homeworks = await self.hw_svc.list_homeworks(user_id)
        exams = await self.exam_svc.list_exams(user_id)

        data: Dict[str, Any] = {
            "courses": [
                {"name": c.name, "units": c.units} for c in courses
            ],
            "homeworks": [
                {
                    "course": h.course.name if h.course else None,
                    "priority": h.priority,
                    "due_date": format_jalali(h.due_date),
                    "description": h.description,
                    "status": h.status,
                }
                for h in homeworks
            ],
            "exams": [
                {
                    "course": e.course.name if e.course else None,
                    "priority": e.priority,
                    "exam_date": format_jalali(e.exam_date),
                    "exam_time": e.exam_time,
                    "location": e.location,
                    "description": e.description,
                }
                for e in exams
            ],
        }
        return json.dumps(data, ensure_ascii=False, indent=2)
