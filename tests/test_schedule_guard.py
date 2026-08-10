"""Tests for the weekday/time-of-day guard."""
from datetime import datetime
from zoneinfo import ZoneInfo

from claude_reset_schedule.schedule_guard import is_within_schedule_window

TAIPEI = ZoneInfo("Asia/Taipei")
START = (8, 45)
END = (20, 0)


def test_weekday_within_hours_is_allowed():
    now = datetime(2026, 8, 10, 9, 0, tzinfo=TAIPEI)  # Monday
    assert is_within_schedule_window(now, START, END) is True


def test_weekday_before_hours_is_blocked():
    now = datetime(2026, 8, 10, 8, 0, tzinfo=TAIPEI)
    assert is_within_schedule_window(now, START, END) is False


def test_weekday_after_hours_is_blocked():
    now = datetime(2026, 8, 10, 21, 0, tzinfo=TAIPEI)
    assert is_within_schedule_window(now, START, END) is False


def test_saturday_is_blocked():
    now = datetime(2026, 8, 15, 9, 0, tzinfo=TAIPEI)  # Saturday
    assert is_within_schedule_window(now, START, END) is False
