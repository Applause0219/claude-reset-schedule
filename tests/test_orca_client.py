"""Tests for parsing `orca account list --json` output."""
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from claude_reset_schedule.orca_client import AccountUsage, fetch_usage, parse_usage

FIXTURE = Path(__file__).parent / "fixtures" / "orca_account_list_sample.json"
ACCOUNT_EMAILS = {
    "ryanchung": "account1@example.com",
    "aplus": "account2@example.com",
}


def test_parse_usage_reads_active_and_inactive_accounts():
    raw = json.loads(FIXTURE.read_text())

    usage = parse_usage(raw, ACCOUNT_EMAILS)

    assert usage["ryanchung"] == AccountUsage(
        used_percent=81, resets_at=datetime(2026, 8, 10, 7, 40, tzinfo=timezone.utc)
    )
    assert usage["aplus"] == AccountUsage(
        used_percent=95, resets_at=datetime(2026, 8, 10, 6, 40, tzinfo=timezone.utc)
    )


def test_parse_usage_ignores_accounts_not_in_the_email_map():
    raw = json.loads(FIXTURE.read_text())

    usage = parse_usage(raw, {"ryanchung": "account1@example.com"})

    assert list(usage.keys()) == ["ryanchung"]


def test_fetch_usage_runs_orca_and_parses_stdout():
    raw_json = FIXTURE.read_text()

    def fake_runner(cmd, capture_output, text, timeout):
        return subprocess.CompletedProcess(cmd, returncode=0, stdout=raw_json, stderr="")

    usage = fetch_usage(ACCOUNT_EMAILS, runner=fake_runner)

    assert usage["ryanchung"].used_percent == 81
    assert usage["aplus"].used_percent == 95


def test_fetch_usage_raises_on_nonzero_exit():
    def fake_runner(cmd, capture_output, text, timeout):
        return subprocess.CompletedProcess(cmd, returncode=1, stdout="", stderr="not logged in")

    try:
        fetch_usage(ACCOUNT_EMAILS, runner=fake_runner)
        assert False, "expected CalledProcessError"
    except subprocess.CalledProcessError:
        pass
