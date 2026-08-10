"""Integration-style tests for the run() orchestration function."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from claude_reset_schedule import config
from claude_reset_schedule.orca_client import AccountUsage
from claude_reset_schedule.run import run
from claude_reset_schedule.state import SchedulerState

TAIPEI = ZoneInfo("Asia/Taipei")


def make_deps(usage, state, ping_results=None, schedule_wake_result=(True, ""), slots=None):
    logs = []
    pings = []
    saved_state = {}

    def fake_log(path, message):
        logs.append(message)

    def fake_ping_account(config_dir):
        pings.append(config_dir)
        if ping_results is None:
            return True, "ok"
        return ping_results.pop(0)

    deps = {
        "fetch_usage": lambda account_emails: usage,
        "ping_account": fake_ping_account,
        "load_state": lambda path, accounts: state,
        "save_state": lambda path, new_state: saved_state.__setitem__("value", new_state),
        "schedule_wake": lambda dt: schedule_wake_result,
        "upcoming_slots": lambda now, schedule_times, days_ahead: (slots if slots is not None else []),
        "log": fake_log,
        "log_path": Path("/unused"),
    }
    return deps, logs, pings, saved_state


def test_run_pings_primary_on_first_ever_run():
    now = datetime(2026, 8, 10, 9, 0, tzinfo=TAIPEI)
    usage = {
        "ryanchung": AccountUsage(used_percent=0.0, resets_at=None),
        "aplus": AccountUsage(used_percent=0.0, resets_at=None),
    }
    state = SchedulerState(last_ping={"ryanchung": None, "aplus": None})
    deps, logs, pings, saved_state = make_deps(usage, state)

    actions = run(now, deps)

    assert actions == ["ryanchung"]
    assert pings == [config.CLAUDE_CONFIG_DIRS["ryanchung"]]
    assert saved_state["value"].last_ping["ryanchung"] == now
    assert any("ping account=ryanchung result=ok" in line for line in logs)


def test_run_rearms_upcoming_slots_before_the_schedule_guard():
    now = datetime(2026, 8, 10, 22, 0, tzinfo=TAIPEI)  # after 20:00 -> guard blocks the rest
    slot = datetime(2026, 8, 17, 9, 0, tzinfo=TAIPEI)
    deps, logs, pings, saved_state = make_deps(
        usage={}, state=SchedulerState(last_ping={}), slots=[slot]
    )

    actions = run(now, deps)

    assert actions == []
    assert pings == []
    assert saved_state == {}
    assert logs == [
        f"rearm wake_at={slot.isoformat()} result=ok",
        "skip outside-schedule-window",
    ]


def test_run_logs_rearm_failure_per_slot_and_continues():
    now = datetime(2026, 8, 10, 22, 0, tzinfo=TAIPEI)
    ok_slot = datetime(2026, 8, 17, 9, 0, tzinfo=TAIPEI)
    bad_slot = datetime(2026, 8, 17, 12, 0, tzinfo=TAIPEI)
    deps, logs, pings, saved_state = make_deps(
        usage={}, state=SchedulerState(last_ping={}), slots=[bad_slot, ok_slot]
    )

    calls = []

    def flaky_schedule_wake(dt):
        calls.append(dt)
        if dt == bad_slot:
            raise RuntimeError("sudo: a password is required")
        return True, ""

    deps["schedule_wake"] = flaky_schedule_wake

    run(now, deps)

    assert calls == [bad_slot, ok_slot]
    assert any(f"rearm wake_at={bad_slot.isoformat()} result=fail" in line for line in logs)
    assert any(f"rearm wake_at={ok_slot.isoformat()} result=ok" in line for line in logs)


def test_run_logs_failure_and_continues_when_usage_fetch_raises():
    now = datetime(2026, 8, 10, 9, 0, tzinfo=TAIPEI)
    deps, logs, pings, saved_state = make_deps(usage={}, state=SchedulerState(last_ping={}))
    deps["fetch_usage"] = lambda account_emails: (_ for _ in ()).throw(RuntimeError("orca not reachable"))

    actions = run(now, deps)

    assert actions == []
    assert pings == []
    assert saved_state == {}
    assert any("usage-fetch-failed" in line for line in logs)


def test_run_falls_back_to_fresh_state_when_load_state_raises():
    now = datetime(2026, 8, 10, 9, 0, tzinfo=TAIPEI)
    usage = {
        "ryanchung": AccountUsage(used_percent=0.0, resets_at=None),
        "aplus": AccountUsage(used_percent=0.0, resets_at=None),
    }
    deps, logs, pings, saved_state = make_deps(usage, state=SchedulerState(last_ping={}))

    def raising_load_state(path, accounts):
        raise ValueError("corrupt state.json")

    deps["load_state"] = raising_load_state

    actions = run(now, deps)

    assert actions == ["ryanchung"]
    assert any("state-load-failed" in line for line in logs)
    assert saved_state["value"].last_ping["ryanchung"] == now


def test_run_logs_failure_and_continues_when_ping_account_raises():
    now = datetime(2026, 8, 10, 9, 0, tzinfo=TAIPEI)
    usage = {
        "ryanchung": AccountUsage(used_percent=0.0, resets_at=None),
        "aplus": AccountUsage(used_percent=0.0, resets_at=None),
    }
    state = SchedulerState(last_ping={"ryanchung": None, "aplus": None})
    deps, logs, pings, saved_state = make_deps(usage, state)

    def raising_ping_account(config_dir):
        pings.append(config_dir)
        raise RuntimeError("claude binary not found")

    deps["ping_account"] = raising_ping_account

    actions = run(now, deps)

    assert actions == ["ryanchung"]
    assert any("ping account=ryanchung result=fail" in line for line in logs)
    assert saved_state["value"].last_ping["ryanchung"] is None


def test_run_logs_failure_when_save_state_raises_but_still_returns_actions():
    now = datetime(2026, 8, 10, 9, 0, tzinfo=TAIPEI)
    usage = {
        "ryanchung": AccountUsage(used_percent=0.0, resets_at=None),
        "aplus": AccountUsage(used_percent=0.0, resets_at=None),
    }
    state = SchedulerState(last_ping={"ryanchung": None, "aplus": None})
    deps, logs, pings, saved_state = make_deps(usage, state)

    def raising_save_state(path, new_state):
        raise OSError("disk full")

    deps["save_state"] = raising_save_state

    actions = run(now, deps)

    assert actions == ["ryanchung"]
    assert any("state-save-failed" in line for line in logs)
