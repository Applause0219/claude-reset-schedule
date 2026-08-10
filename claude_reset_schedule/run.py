"""Entry point invoked by launchd at each scheduled check time."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from claude_reset_schedule import config
from claude_reset_schedule.decide import decide_actions
from claude_reset_schedule.orca_client import fetch_usage
from claude_reset_schedule.ping import ping_account
from claude_reset_schedule.schedule_guard import is_within_schedule_window
from claude_reset_schedule.state import SchedulerState, load_state, save_state
from claude_reset_schedule.wake_schedule import schedule_wake, upcoming_slots


def log(path: Path, message: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone().isoformat()
    with path.open("a") as f:
        f.write(f"{timestamp} {message}\n")


def run(now: datetime, deps: dict) -> list[str]:
    """Run one scheduler check.

    `deps` carries injectable side-effecting callables (fetch_usage,
    ping_account, load_state, save_state, schedule_wake, upcoming_slots,
    log, log_path) so this can be exercised in tests without touching the
    network, sudo, or real files.
    """
    log_path = deps["log_path"]

    # Re-arm every upcoming slot for the next config.WAKE_REARM_DAYS_AHEAD
    # days on every run, regardless of whether this particular fire falls
    # inside the check window below — a scheduled wake must survive even a
    # catch-up fire that lands outside the normal hours, and reseeding the
    # whole week (not just this run's own slot) makes the wake chain
    # self-healing instead of dependent on catching every single fire.
    for slot in deps["upcoming_slots"](now, config.SCHEDULE_TIMES, config.WAKE_REARM_DAYS_AHEAD):
        try:
            rearm_ok, rearm_message = deps["schedule_wake"](slot)
        except Exception as exc:  # noqa: BLE001 - a raised rearm failure is logged, not fatal
            deps["log"](log_path, f"rearm wake_at={slot.isoformat()} result=fail detail={exc!r}")
            continue
        if rearm_ok:
            deps["log"](log_path, f"rearm wake_at={slot.isoformat()} result=ok")
        else:
            deps["log"](log_path, f"rearm wake_at={slot.isoformat()} result=fail detail={rearm_message}")

    if not is_within_schedule_window(now, config.SCHEDULE_WINDOW_START, config.SCHEDULE_WINDOW_END):
        deps["log"](log_path, "skip outside-schedule-window")
        return []

    try:
        usage = deps["fetch_usage"](config.ACCOUNT_EMAILS)
    except Exception as exc:  # noqa: BLE001 - any failure here is logged, not raised
        deps["log"](log_path, f"skip usage-fetch-failed error={exc!r}")
        return []

    try:
        state = deps["load_state"](Path(config.STATE_PATH), config.ACCOUNTS)
    except Exception as exc:  # noqa: BLE001 - corrupt/unreadable state must not brick the scheduler
        deps["log"](log_path, f"skip state-load-failed error={exc!r}")
        state = SchedulerState(last_ping={account: None for account in config.ACCOUNTS})

    actions = decide_actions(
        now=now,
        usage=usage,
        state=state,
        accounts=config.ACCOUNTS,
        threshold_percent=config.THRESHOLD_PERCENT,
        window=config.WINDOW,
        grace_before_reset=config.GRACE_BEFORE_RESET,
    )

    for account in actions:
        try:
            config_dir = config.CLAUDE_CONFIG_DIRS[account]
            success, message = deps["ping_account"](config_dir)
        except Exception as exc:  # noqa: BLE001 - a raised ping failure is logged, not fatal
            deps["log"](log_path, f"ping account={account} result=fail detail={exc!r}")
            continue
        if success:
            state.last_ping[account] = now
            deps["log"](log_path, f"ping account={account} result=ok")
        else:
            deps["log"](log_path, f"ping account={account} result=fail detail={message}")

    try:
        deps["save_state"](Path(config.STATE_PATH), state)
    except Exception as exc:  # noqa: BLE001 - a raised save failure is logged, not fatal
        deps["log"](log_path, f"state-save-failed error={exc!r}")

    return actions


def main() -> None:
    now = datetime.now().astimezone()
    deps = {
        "fetch_usage": fetch_usage,
        "ping_account": ping_account,
        "load_state": load_state,
        "save_state": save_state,
        "schedule_wake": schedule_wake,
        "upcoming_slots": upcoming_slots,
        "log": log,
        "log_path": Path(config.LOG_PATH),
    }
    run(now, deps)


if __name__ == "__main__":
    main()
