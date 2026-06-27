"""
Generic async repository base class.
"""
from __future__ import annotations

from typing import Any, Generic, List, Optional, Type, TypeVar

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """
    Provides common CRUD operations for an ORM model.

    Subclasses must set `model` class attribute.
    """

    model: Type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, record_id: int) -> Optional[ModelT]:
        """Return a single record by primary key, or None."""
        return await self.session.get(self.model, record_id)

    async def get_all(self, **filters: Any) -> List[ModelT]:
        """Return all records matching keyword filters."""
        stmt = select(self.model)
        for attr, value in filters.items():
            stmt = stmt.where(getattr(self.model, attr) == value)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, **kwargs: Any) -> ModelT:
        """Create and persist a new record."""
        obj = self.model(**kwargs)
        self.session.add(obj)
        await self.session.flush()
        await self.session.refresh(obj)
        return obj

    async def update(self, record_id: int, **kwargs: Any) -> Optional[ModelT]:
        """Update fields on an existing record and return it."""
        obj = await self.get_by_id(record_id)
        if obj is None:
            return None
        for attr, value in kwargs.items():
            setattr(obj, attr, value)
        await self.session.flush()
        await self.session.refresh(obj)
        return obj

    async def delete_by_id(self, record_id: int) -> bool:
        """Delete a record by primary key. Returns True if deleted."""
        obj = await self.get_by_id(record_id)
        if obj is None:
            return False
        await self.session.delete(obj)
        await self.session.flush()
        return True

    async def delete_where(self, **filters: Any) -> int:
        """Delete all records matching filters. Returns number deleted."""
        stmt = delete(self.model)
        for attr, value in filters.items():
            stmt = stmt.where(getattr(self.model, attr) == value)
        result = await self.session.execute(stmt)
        return result.rowcount  # type: ignore[return-value]
