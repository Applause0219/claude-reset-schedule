"""Tests for scheduled-wake re-arming."""
import subprocess
from datetime import datetime

from claude_reset_schedule.wake_schedule import (
    format_pmset_datetime,
    schedule_wake,
    upcoming_slots,
)


def test_upcoming_slots_includes_only_weekdays_and_future_times():
    now = datetime(2026, 8, 10, 10, 0)  # Monday 10:00
    schedule_times = [(9, 0), (12, 0), (15, 0), (18, 0)]
    slots = upcoming_slots(now, schedule_times, days_ahead=0)
    assert slots == [
        datetime(2026, 8, 10, 12, 0),
        datetime(2026, 8, 10, 15, 0),
        datetime(2026, 8, 10, 18, 0),
    ]


def test_upcoming_slots_skips_weekends():
    now = datetime(2026, 8, 14, 19, 0)  # Friday 19:00, after the last slot
    schedule_times = [(9, 0), (12, 0), (15, 0), (18, 0)]
    slots = upcoming_slots(now, schedule_times, days_ahead=3)  # covers Sat/Sun/Mon
    assert slots == [
        datetime(2026, 8, 17, 9, 0),
        datetime(2026, 8, 17, 12, 0),
        datetime(2026, 8, 17, 15, 0),
        datetime(2026, 8, 17, 18, 0),
    ]


def test_format_pmset_datetime_matches_pmset_syntax():
    dt = datetime(2026, 8, 17, 9, 0, 0)
    assert format_pmset_datetime(dt) == "08/17/26 09:00:00"


def test_schedule_wake_cancels_any_existing_entry_before_scheduling():
    calls = []

    def fake_runner(cmd, capture_output, text, timeout):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, returncode=0, stdout="", stderr="")

    ok, _ = schedule_wake(datetime(2026, 8, 17, 9, 0, 0), runner=fake_runner)

    assert ok is True
    assert calls == [
        ["/usr/bin/sudo", "/usr/bin/pmset", "schedule", "cancel", "wakeorpoweron", "08/17/26 09:00:00"],
        ["/usr/bin/sudo", "/usr/bin/pmset", "schedule", "wakeorpoweron", "08/17/26 09:00:00"],
    ]


def test_schedule_wake_reports_failure_on_nonzero_exit():
    def fake_runner(cmd, capture_output, text, timeout):
        if "cancel" in cmd:
            return subprocess.CompletedProcess(cmd, returncode=0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            cmd, returncode=1, stdout="", stderr="sudo: a password is required"
        )

    ok, message = schedule_wake(datetime(2026, 8, 17, 9, 0, 0), runner=fake_runner)

    assert ok is False
    assert "password" in message


def test_schedule_wake_still_schedules_when_cancel_raises():
    def fake_runner(cmd, capture_output, text, timeout):
        if "cancel" in cmd:
            raise RuntimeError("no such scheduled event")
        return subprocess.CompletedProcess(cmd, returncode=0, stdout="", stderr="")

    ok, _ = schedule_wake(datetime(2026, 8, 17, 9, 0, 0), runner=fake_runner)

    assert ok is True
