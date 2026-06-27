"""
ORM model for tracking sent reminders to avoid duplicates.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

if TYPE_CHECKING:
    from .user import User


class ReminderLog(Base):
    """Tracks every reminder that has been sent to a user."""

    __tablename__ = "reminder_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    """'homework' or 'exam'"""
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    offset_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationship
    user: Mapped["User"] = relationship("User", back_populates="reminder_logs")

    def __repr__(self) -> str:
        return (
            f"<ReminderLog id={self.id} user={self.user_id} "
            f"type={self.entity_type!r} entity={self.entity_id} "
            f"offset={self.offset_hours}h>"
        )
