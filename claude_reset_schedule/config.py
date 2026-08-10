"""Static configuration for the Claude account reset scheduler."""
from __future__ import annotations

import os
from datetime import timedelta

ACCOUNTS = ["ryanchung", "aplus"]

ACCOUNT_EMAILS = {
    "ryanchung": os.environ.get("CLAUDE_RESET_ACCOUNT_1_EMAIL", ""),
    "aplus": os.environ.get("CLAUDE_RESET_ACCOUNT_2_EMAIL", ""),
}

CLAUDE_CONFIG_DIRS = {
    "ryanchung": os.path.expanduser("~/.claude-accounts/ryanchung"),
    "aplus": os.path.expanduser("~/.claude-accounts/aplus"),
}

THRESHOLD_PERCENT = 85.0
WINDOW = timedelta(hours=5)
GRACE_BEFORE_RESET = timedelta(minutes=15)

SCHEDULE_TIMES = [(9, 0), (12, 0), (15, 0), (18, 0)]  # (hour, minute), Asia/Taipei
SCHEDULE_WINDOW_START = (8, 45)
SCHEDULE_WINDOW_END = (20, 0)
WAKE_REARM_DAYS_AHEAD = 7

STATE_DIR = os.path.expanduser("~/.claude-reset-schedule")
STATE_PATH = os.path.join(STATE_DIR, "state.json")
LOG_PATH = os.path.join(STATE_DIR, "run.log")
