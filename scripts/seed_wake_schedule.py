"""One-time seed: queue pmset wake events for the next N days of scheduled checks.

Run via install.sh after the LaunchAgent and the passwordless-sudo rule for
pmset are in place.
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from claude_reset_schedule import config
from claude_reset_schedule.wake_schedule import schedule_wake, upcoming_slots

TAIPEI = ZoneInfo("Asia/Taipei")


def main() -> None:
    now = datetime.now(TAIPEI)
    for slot in upcoming_slots(now, config.SCHEDULE_TIMES, config.WAKE_REARM_DAYS_AHEAD):
        try:
            ok, message = schedule_wake(slot)
        except Exception as exc:  # noqa: BLE001 - one bad slot must not abort the rest of the seed
            print(f"{slot.isoformat()} -> FAILED: {exc!r}")
            continue
        status = "ok" if ok else f"FAILED: {message}"
        print(f"{slot.isoformat()} -> {status}")


if __name__ == "__main__":
    main()
