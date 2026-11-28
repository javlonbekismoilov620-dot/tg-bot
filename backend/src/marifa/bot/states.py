from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class OnboardingSG(StatesGroup):
    intro = State()
    name = State()
    interests = State()
    genres = State()
    goal = State()
    goal_period = State()
    goal_unit = State()
    goal_target = State()
    privacy = State()


class SettingsSG(StatesGroup):
    name = State()
    interests = State()
    genres = State()


class ShelfSG(StatesGroup):
    note = State()


class LogSG(StatesGroup):
    pages = State()
    minutes = State()


class GoalSG(StatesGroup):
    period = State()
    unit = State()
    target = State()


class ReviewSG(StatesGroup):
    text = State()


class RecommendSG(StatesGroup):
    topic = State()
