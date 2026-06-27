"""
All FSM state groups for every wizard flow in the bot.
"""
from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


# ── Course States ─────────────────────────────────────────────────────────────

class AddCourseStates(StatesGroup):
    """Wizard for adding a new course."""
    waiting_name = State()
    waiting_units = State()


class EditCourseStates(StatesGroup):
    """Wizard for editing an existing course."""
    select_course = State()
    select_field = State()
    waiting_new_name = State()
    waiting_new_units = State()


class DeleteCourseStates(StatesGroup):
    """Confirmation before deleting a course."""
    confirm = State()


# ── Schedule States ───────────────────────────────────────────────────────────

class RegisterScheduleStates(StatesGroup):
    """Step-through wizard to register the full weekly schedule."""
    selecting_course = State()
    entering_location = State()


class EditScheduleStates(StatesGroup):
    """Edit a single schedule slot."""
    select_day = State()
    select_slot = State()
    select_course = State()
    entering_location = State()


class DeleteScheduleStates(StatesGroup):
    """Confirmation for clearing the schedule."""
    confirm = State()


# ── Homework States ───────────────────────────────────────────────────────────

class AddHomeworkStates(StatesGroup):
    """Wizard for adding homework."""
    select_course = State()
    select_priority = State()
    enter_year = State()
    enter_month = State()
    enter_day = State()
    enter_description = State()


class EditHomeworkStates(StatesGroup):
    """Wizard for editing homework."""
    select_homework = State()
    select_field = State()
    enter_new_value = State()


class DeleteHomeworkStates(StatesGroup):
    """Confirmation for deleting homework."""
    confirm = State()


# ── Exam States ───────────────────────────────────────────────────────────────

class AddExamStates(StatesGroup):
    """Wizard for adding an exam."""
    select_course = State()
    select_priority = State()
    enter_year = State()
    enter_month = State()
    enter_day = State()
    enter_time = State()
    enter_location = State()
    enter_description = State()


class EditExamStates(StatesGroup):
    """Wizard for editing an exam."""
    select_exam = State()
    select_field = State()
    enter_new_value = State()


class DeleteExamStates(StatesGroup):
    """Confirmation for deleting an exam."""
    confirm = State()


# ── Settings States ───────────────────────────────────────────────────────────

class SettingsStates(StatesGroup):
    """Settings sub-menu flows."""
    main = State()
    change_timezone = State()
    change_reminder_time = State()
    confirm_delete_all = State()
