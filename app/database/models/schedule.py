"""
ORM model for weekly class schedules.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

if TYPE_CHECKING:
    from .user import User
    from .course import Course


class Schedule(Base):
    """
    A single time-slot entry in a weekly class schedule.

    weekday: 0=Saturday, 1=Sunday, 2=Monday, 3=Tuesday, 4=Wednesday
    time_slot: one of the five defined 2-hour windows
    """

    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="SET NULL"), nullable=True
    )
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    """0=Saturday … 4=Wednesday"""
    time_slot: Mapped[str] = mapped_column(String(20), nullable=False)
    """e.g. '08:00-10:00'"""
    location: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="schedules")
    course: Mapped[Optional["Course"]] = relationship("Course", back_populates="schedules")

    def __repr__(self) -> str:
        return (
            f"<Schedule id={self.id} weekday={self.weekday} "
            f"slot={self.time_slot!r} course_id={self.course_id}>"
        )
