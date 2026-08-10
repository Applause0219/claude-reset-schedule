"""Guard that keeps the scheduler from doing anything outside its intended window."""
from __future__ import annotations

from datetime import datetime


def is_within_schedule_window(
    now: datetime,
    window_start: tuple[int, int],
    window_end: tuple[int, int],
) -> bool:
    if now.weekday() > 4:  # Monday=0 ... Sunday=6; only Mon-Fri
        return False

    start_minutes = window_start[0] * 60 + window_start[1]
    end_minutes = window_end[0] * 60 + window_end[1]
    now_minutes = now.hour * 60 + now.minute

    return start_minutes <= now_minutes <= end_minutes
