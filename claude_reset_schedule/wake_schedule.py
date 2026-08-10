"""Keep macOS scheduled-wake events queued so the Mac wakes for each check."""
from __future__ import annotations

import subprocess
from datetime import datetime, timedelta
from typing import Callable

SUDO_BIN = "/usr/bin/sudo"
PMSET_BIN = "/usr/bin/pmset"


def upcoming_slots(
    now: datetime,
    schedule_times: list[tuple[int, int]],
    days_ahead: int,
) -> list[datetime]:
    slots = []
    for day_offset in range(days_ahead + 1):
        day = now + timedelta(days=day_offset)
        if day.weekday() > 4:
            continue
        for hour, minute in schedule_times:
            candidate = day.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if candidate > now:
                slots.append(candidate)
    return slots


def format_pmset_datetime(dt: datetime) -> str:
    return dt.strftime("%m/%d/%y %H:%M:%S")


def schedule_wake(
    dt: datetime,
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> tuple[bool, str]:
    # `pmset schedule wakeorpoweron` always appends a new entry rather than
    # replacing a matching one (confirmed empirically) — reseeding the same
    # slot on every run would otherwise accumulate duplicate wake events
    # without bound. Best-effort cancel any existing entry for this exact
    # slot first; if there's nothing to cancel, or the cancel itself fails,
    # that must not block the real scheduling attempt below.
    try:
        runner(
            [SUDO_BIN, PMSET_BIN, "schedule", "cancel", "wakeorpoweron", format_pmset_datetime(dt)],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception:  # noqa: BLE001 - best-effort de-dup, never fatal
        pass

    result = runner(
        [SUDO_BIN, PMSET_BIN, "schedule", "wakeorpoweron", format_pmset_datetime(dt)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode == 0:
        return True, result.stdout.strip()
    return False, result.stderr.strip()
