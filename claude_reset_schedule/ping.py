"""Send a minimal non-interactive prompt through a specific account's Claude Code credentials."""
from __future__ import annotations

import os
import subprocess
from typing import Callable

CLAUDE_BIN = os.path.expanduser("~/.local/bin/claude")


def ping_account(
    config_dir: str,
    prompt: str = "ping",
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> tuple[bool, str]:
    env = os.environ.copy()
    env["CLAUDE_CONFIG_DIR"] = config_dir

    result = runner(
        [CLAUDE_BIN, "-p", prompt],
        env=env,
        cwd=os.path.expanduser("~"),
        capture_output=True,
        text=True,
        timeout=120,
    )

    if result.returncode == 0:
        return True, result.stdout.strip()
    return False, result.stderr.strip()
