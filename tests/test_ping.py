"""Tests for ping_account's subprocess wiring."""
import subprocess

from claude_reset_schedule.ping import ping_account


def test_ping_account_sets_config_dir_env_and_returns_success():
    captured = {}

    def fake_runner(cmd, env, cwd, capture_output, text, timeout):
        captured["cmd"] = cmd
        captured["config_dir"] = env["CLAUDE_CONFIG_DIR"]
        return subprocess.CompletedProcess(cmd, returncode=0, stdout="ok\n", stderr="")

    success, message = ping_account("/tmp/fake-config", runner=fake_runner)

    assert success is True
    assert message == "ok"
    assert captured["cmd"][-2:] == ["-p", "ping"]
    assert captured["config_dir"] == "/tmp/fake-config"


def test_ping_account_reports_failure_on_nonzero_exit():
    def fake_runner(cmd, env, cwd, capture_output, text, timeout):
        return subprocess.CompletedProcess(cmd, returncode=1, stdout="", stderr="Not authenticated\n")

    success, message = ping_account("/tmp/fake-config", runner=fake_runner)

    assert success is False
    assert message == "Not authenticated"
