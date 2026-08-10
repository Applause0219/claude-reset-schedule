"""Persist last-ping timestamps for each account between scheduler runs."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class SchedulerState:
    last_ping: dict[str, datetime | None] = field(default_factory=dict)


def load_state(path: Path, accounts: list[str]) -> SchedulerState:
    if not path.exists():
        return SchedulerState(last_ping={account: None for account in accounts})

    raw = json.loads(path.read_text())
    stored = raw.get("last_ping", {})
    last_ping = {
        account: (datetime.fromisoformat(stored[account]) if stored.get(account) else None)
        for account in accounts
    }
    return SchedulerState(last_ping=last_ping)


def save_state(path: Path, state: SchedulerState) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = {
        "last_ping": {
            account: (ts.isoformat() if ts else None)
            for account, ts in state.last_ping.items()
        }
    }
    tmp_path = Path(str(path) + ".tmp")
    tmp_path.write_text(json.dumps(raw, indent=2))
    tmp_path.replace(path)
