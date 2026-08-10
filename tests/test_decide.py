"""Tests for the scheduler's pure ping-decision logic."""
from datetime import datetime, timedelta, timezone

from claude_reset_schedule.decide import decide_actions
from claude_reset_schedule.orca_client import AccountUsage
from claude_reset_schedule.state import SchedulerState

NOW = datetime(2026, 8, 10, 12, 0, tzinfo=timezone.utc)
ACCOUNTS = ["ryanchung", "aplus"]
THRESHOLD = 85.0
WINDOW = timedelta(hours=5)
GRACE = timedelta(minutes=15)
LOW_USAGE = AccountUsage(used_percent=0.0, resets_at=None)


def run(usage, state):
    return decide_actions(
        now=NOW,
        usage=usage,
        state=state,
        accounts=ACCOUNTS,
        threshold_percent=THRESHOLD,
        window=WINDOW,
        grace_before_reset=GRACE,
    )


def test_bootstrap_triggers_primary_when_never_pinged():
    state = SchedulerState(last_ping={"ryanchung": None, "aplus": None})
    usage = {"ryanchung": LOW_USAGE, "aplus": LOW_USAGE}

    assert run(usage, state) == ["ryanchung"]


def test_bootstrap_skipped_when_primary_window_still_fresh():
    state = SchedulerState(last_ping={"ryanchung": NOW - timedelta(hours=1), "aplus": None})
    usage = {"ryanchung": LOW_USAGE, "aplus": LOW_USAGE}

    assert run(usage, state) == []


def test_backup_triggered_when_primary_over_threshold_and_backup_not_fresh():
    state = SchedulerState(last_ping={"ryanchung": NOW - timedelta(hours=4), "aplus": None})
    usage = {
        "ryanchung": AccountUsage(used_percent=90.0, resets_at=NOW + timedelta(hours=1)),
        "aplus": LOW_USAGE,
    }

    assert run(usage, state) == ["aplus"]


def test_backup_not_triggered_when_backup_already_fresh():
    state = SchedulerState(
        last_ping={"ryanchung": NOW - timedelta(hours=4), "aplus": NOW - timedelta(minutes=30)}
    )
    usage = {
        "ryanchung": AccountUsage(used_percent=90.0, resets_at=NOW + timedelta(hours=1)),
        "aplus": AccountUsage(used_percent=20.0, resets_at=NOW + timedelta(hours=4, minutes=30)),
    }

    assert run(usage, state) == []


def test_backup_not_triggered_when_primary_about_to_reset_naturally():
    state = SchedulerState(
        last_ping={"ryanchung": NOW - timedelta(hours=4, minutes=50), "aplus": None}
    )
    usage = {
        "ryanchung": AccountUsage(used_percent=95.0, resets_at=NOW + timedelta(minutes=10)),
        "aplus": LOW_USAGE,
    }

    assert run(usage, state) == []


def test_both_accounts_capped_and_already_fresh_triggers_nothing():
    state = SchedulerState(
        last_ping={"ryanchung": NOW - timedelta(hours=4), "aplus": NOW - timedelta(minutes=10)}
    )
    usage = {
        "ryanchung": AccountUsage(used_percent=90.0, resets_at=NOW + timedelta(hours=1)),
        "aplus": AccountUsage(used_percent=90.0, resets_at=NOW + timedelta(hours=4, minutes=50)),
    }

    assert run(usage, state) == []
