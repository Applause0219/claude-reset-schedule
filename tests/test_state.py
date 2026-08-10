"""Tests for scheduler state persistence."""
from datetime import datetime, timezone
from pathlib import Path

from claude_reset_schedule.state import SchedulerState, load_state, save_state


def test_load_state_missing_file_returns_all_none(tmp_path: Path):
    state = load_state(tmp_path / "state.json", accounts=["ryanchung", "aplus"])
    assert state.last_ping == {"ryanchung": None, "aplus": None}


def test_save_then_load_round_trips_timestamps(tmp_path: Path):
    path = tmp_path / "state.json"
    ts = datetime(2026, 8, 10, 9, 0, 3, tzinfo=timezone.utc)
    original = SchedulerState(last_ping={"ryanchung": ts, "aplus": None})

    save_state(path, original)
    loaded = load_state(path, accounts=["ryanchung", "aplus"])

    assert loaded.last_ping == {"ryanchung": ts, "aplus": None}
