# claude-reset-schedule

Keeps two Claude Code accounts' 5-hour session windows available during
work hours, automatically — even while the laptop is asleep.

## How it works

Claude Pro/Max has a rolling 5-hour usage window per account, starting from
that account's first message. This tool pings two separate accounts
(via isolated `CLAUDE_CONFIG_DIR` credentials) on a fixed weekday schedule
(09:00 / 12:00 / 15:00 / 18:00, local time), and uses live usage data from
[Orca](https://github.com/) (`orca account list --json`) to open a backup
account's window early whenever the other account is about to run out of
capacity — so there's always a fresh account ready, without manually
switching logins mid-day.

It relies on macOS scheduled wake (`pmset`) so the checks still fire when
the laptop is asleep, and re-seeds the whole upcoming week's wake events on
every run so the schedule is self-healing if a fire is ever missed.

## Requirements

- macOS with `pmset` and `launchd` (this is a macOS-only tool)
- Python 3 (the scheduled job runs under the system `/usr/bin/python3`;
  no third-party packages are required at runtime)
- Two Claude Code accounts, managed by [Orca](https://github.com/), on the
  same machine
- [`pytest`](https://pytest.org) if you want to run the test suite (dev-only)

## Setup

1. Log in to each account under its own isolated credential directory:

   ```bash
   CLAUDE_CONFIG_DIR=~/.claude-accounts/account1 claude login
   CLAUDE_CONFIG_DIR=~/.claude-accounts/account2 claude login
   ```

   (Update `claude_reset_schedule/config.py`'s `CLAUDE_CONFIG_DIRS` if you
   use different directory names.)

2. Run the installer, passing the two accounts' emails as they appear in
   `orca account list --json` (so the scheduler can match live usage data
   back to the right account):

   ```bash
   CLAUDE_RESET_ACCOUNT_1_EMAIL=you1@example.com \
   CLAUDE_RESET_ACCOUNT_2_EMAIL=you2@example.com \
   ./scripts/install.sh
   ```

   This installs a `launchd` LaunchAgent, sets up a narrowly-scoped
   passwordless-sudo rule for `pmset schedule wakeorpoweron` (prompts for
   your password once), and seeds the next week of scheduled wake events.

3. Check `~/.claude-reset-schedule/run.log` after the next scheduled time
   to confirm it ran.

## Configuration

All tunables live in `claude_reset_schedule/config.py`: the two account
keys, the usage threshold that triggers a backup ping, the check times,
and the work-hour window.

## Development

```bash
pip install -r requirements-dev.txt
pytest -v
```

## Re-installing after moving the repo

`scripts/install.sh` bakes the repo's absolute path into the installed
LaunchAgent. If you move or re-clone the repo, re-run `install.sh` from
the new location.
