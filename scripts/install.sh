#!/usr/bin/env bash
# Usage:
#   CLAUDE_RESET_ACCOUNT_1_EMAIL=you1@example.com \
#   CLAUDE_RESET_ACCOUNT_2_EMAIL=you2@example.com \
#   ./scripts/install.sh
#
# The two emails must match the accounts Orca has managed on this host
# (`orca account list --json`) so the scheduler can read their live usage.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLIST_SRC="$REPO_DIR/launchd/com.claude-reset-schedule.run.plist"
PLIST_DEST="$HOME/Library/LaunchAgents/com.claude-reset-schedule.run.plist"
SUDOERS_FILE="/etc/sudoers.d/claude-reset-schedule"

: "${CLAUDE_RESET_ACCOUNT_1_EMAIL:?Set CLAUDE_RESET_ACCOUNT_1_EMAIL to your first Claude account's email before running install.sh}"
: "${CLAUDE_RESET_ACCOUNT_2_EMAIL:?Set CLAUDE_RESET_ACCOUNT_2_EMAIL to your second Claude account's email before running install.sh}"

echo "== Claude reset scheduler install =="

echo "1) Installing LaunchAgent..."
mkdir -p "$HOME/Library/LaunchAgents"
sed \
    -e "s|__REPO_DIR__|$REPO_DIR|g" \
    -e "s|__HOME__|$HOME|g" \
    -e "s|__ACCOUNT_1_EMAIL__|$CLAUDE_RESET_ACCOUNT_1_EMAIL|g" \
    -e "s|__ACCOUNT_2_EMAIL__|$CLAUDE_RESET_ACCOUNT_2_EMAIL|g" \
    "$PLIST_SRC" > "$PLIST_DEST"
launchctl unload "$PLIST_DEST" 2>/dev/null || true
launchctl load "$PLIST_DEST"
echo "   Loaded $PLIST_DEST"

echo "2) Configuring passwordless sudo for 'pmset schedule' wake/cancel (will prompt for your password once)..."
{
    echo "$(whoami) ALL=(root) NOPASSWD: /usr/bin/pmset schedule wakeorpoweron *"
    echo "$(whoami) ALL=(root) NOPASSWD: /usr/bin/pmset schedule cancel wakeorpoweron *"
} | sudo tee "$SUDOERS_FILE" > /dev/null
sudo chmod 440 "$SUDOERS_FILE"
sudo visudo -c -f "$SUDOERS_FILE"
echo "   Wrote and validated $SUDOERS_FILE"

echo "3) Seeding the next 7 days of scheduled wake events..."
PYTHONPATH="$REPO_DIR" python3 "$REPO_DIR/scripts/seed_wake_schedule.py"

echo "== Done. =="
echo "Reminder: log in to each Claude account once before relying on the scheduler:"
echo "  CLAUDE_CONFIG_DIR=~/.claude-accounts/ryanchung claude login"
echo "  CLAUDE_CONFIG_DIR=~/.claude-accounts/aplus claude login"
