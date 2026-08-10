"""Pure decision logic for which accounts to ping on a scheduler run."""
from __future__ import annotations

from datetime import datetime, timedelta

from claude_reset_schedule.orca_client import AccountUsage
from claude_reset_schedule.state import SchedulerState


def decide_actions(
    now: datetime,
    usage: dict[str, AccountUsage],
    state: SchedulerState,
    accounts: list[str],
    threshold_percent: float,
    window: timedelta,
    grace_before_reset: timedelta,
) -> list[str]:
    def is_fresh(account: str) -> bool:
        last = state.last_ping.get(account)
        return last is not None and (now - last) < window

    def needs_backup(account: str) -> bool:
        account_usage = usage.get(account)
        if account_usage is None or account_usage.used_percent < threshold_percent:
            return False
        if account_usage.resets_at is not None and account_usage.resets_at - now < grace_before_reset:
            return False  # About to reset naturally; no need to intervene.
        return True

    # This function assumes exactly two accounts; the nested loop below
    # only yields correct 1-to-1 primary/backup behavior when
    # len(accounts) == 2.
    primary = accounts[0]
    actions: list[str] = []

    if not is_fresh(primary):
        actions.append(primary)

    for account in accounts:
        if not needs_backup(account):
            continue
        for backup in accounts:
            if backup == account or backup in actions:
                continue
            if not is_fresh(backup):
                actions.append(backup)

    return actions
