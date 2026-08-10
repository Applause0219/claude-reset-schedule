"""Read live Claude session usage for both managed accounts via the Orca CLI."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

ORCA_BIN = "/opt/homebrew/bin/orca"


@dataclass
class AccountUsage:
    used_percent: float
    resets_at: datetime | None


def parse_usage(raw: dict, account_emails: dict[str, str]) -> dict[str, AccountUsage]:
    claude = raw["result"]["claude"]
    email_by_id = {account["id"]: account["email"] for account in claude["accounts"]}
    key_by_email = {email: key for key, email in account_emails.items()}

    rate_limits = raw["result"]["rateLimits"]["claude"]
    usage: dict[str, AccountUsage] = {}

    active_id = claude.get("activeAccountId")
    if active_id is not None:
        active_email = email_by_id.get(active_id)
        if active_email in key_by_email:
            usage[key_by_email[active_email]] = _to_usage(rate_limits.get("session"))

    for entry in rate_limits.get("inactiveClaudeAccounts", []):
        email = email_by_id.get(entry["accountId"])
        if email in key_by_email:
            usage[key_by_email[email]] = _to_usage(entry["rateLimits"].get("session"))

    return usage


def _to_usage(session: dict | None) -> AccountUsage:
    if session is None:
        return AccountUsage(used_percent=0.0, resets_at=None)
    resets_at_ms = session.get("resetsAt")
    resets_at = (
        datetime.fromtimestamp(resets_at_ms / 1000, tz=timezone.utc) if resets_at_ms else None
    )
    return AccountUsage(used_percent=session["usedPercent"], resets_at=resets_at)


def fetch_usage(
    account_emails: dict[str, str],
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> dict[str, AccountUsage]:
    result = runner(
        [ORCA_BIN, "account", "list", "--json"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    result.check_returncode()
    raw = json.loads(result.stdout)
    return parse_usage(raw, account_emails)
