"""
Collect and expose all handler routers.
Order matters: more-specific routers should come before catch-all ones.
"""
from aiogram import Router

from .start import router as start_router
from .courses import router as courses_router
from .classes import router as classes_router
from .homework import router as homework_router
from .exams import router as exams_router
from .dashboard import router as dashboard_router
from .settings import router as settings_router


def setup_routers(main_router: Router) -> None:
    """Include all sub-routers into the main dispatcher router."""
    main_router.include_router(start_router)
    main_router.include_router(courses_router)
    main_router.include_router(classes_router)
    main_router.include_router(homework_router)
    main_router.include_router(exams_router)
    main_router.include_router(dashboard_router)
    main_router.include_router(settings_router)


__all__ = ["setup_routers"]
