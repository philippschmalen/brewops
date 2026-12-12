import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "copilot_command_guard.py"


def run_guard(payload, *, cwd=ROOT):
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=cwd,
        check=True,
    )
    assert result.stderr == ""
    return json.loads(result.stdout) if result.stdout else None


@pytest.mark.parametrize(
    "command",
    [
        "git push --force-with-lease",
        "git push --force-with-lease=main:abc origin main",
        "git push origin main --force",
        "git push -vf origin main",
        "git push --force-if-includes",
        "git push --mirror",
        "git push origin +HEAD:main",
        "git push origin :main",
        "git push --delete origin main",
        "git push -d origin tag v1",
        "git -C /tmp -c color.ui=false push --force",
        "git --git-dir=.git reset --hard HEAD~1",
        "git clean -fdx",
        "git clean -i",
        "git branch -D old",
        "git branch -df old",
        "git branch --delete --force old",
        "git branch -f old HEAD",
        "git tag -d v1",
        "git tag -f v1",
        "git checkout main",
        "git checkout -- file.py",
        "git checkout HEAD file.py",
        "git checkout -B main",
        "git checkout -bf new",
        "git restore .",
        "git restore --source HEAD file.py",
        "git restore -SW .",
        "git switch --discard-changes main",
        "git switch -C main",
        "pip --version",
        "pip3 install requests",
        "/opt/venv/bin/pip3.11 freeze",
        "python -m pip install requests",
        "python3.11 -I -m pip list",
        "python3 -mpip --version",
        "python3 -Im pip --version",
        "python3 -Impip --version",
        "python3 -m pip.__main__ --version",
        "python3 -W ignore -X dev -m pip --version",
        "python scripts/setup_check.py",
        "python3 -m pytest",
        "/usr/bin/python3.11 --version",
        "env TEST=1 python3 --version",
        "command python --version",
        "bash -lc 'python3 --version'",
        "uv run pytest && python3 --version",
        "uv run python -m pip --version",
        "uv run python -Im pip --version",
        "uv run python -m pip.__main__ --version",
        "uv pip install requests",
        "uv --directory . pip list",
        "uv run pip --version",
        "uv run --with pip python -m pip --version",
        "uv tool run pip --version",
        "uvx --from pip pip --version",
        "env TEST=1 pip install requests",
        "env -S 'pip --version'",
        "env --split-string='python3 -m pip' --version",
        "TEST=1 command git push -f",
        "command git push -f -v",
        "command -- git push --force -v",
        "exec git reset --hard",
        "nohup pip3 --version",
        "sudo -u nobody pip3 --version",
        "sudo -n pip3 --version",
        "nice -n 10 git push --force",
        "command -p git push --force",
        "git status && git push --force",
        "echo ok; pip --version",
        "git status\npip --version",
        "git status # harmless comment\npip --version",
        "printf test | pip --version",
        "(git push --force)",
        "if git push -f; then echo done; fi",
        "bash -lc 'git push --force'",
        "sh -c 'bash -c \"uv pip list\"'",
    ],
)
def test_blocks_command(command):
    decision = run_guard({"toolName": "bash", "toolArgs": {"command": command}})
    assert decision["permissionDecision"] == "deny"
    assert decision["permissionDecisionReason"]


@pytest.mark.parametrize(
    "command",
    [
        "git status",
        "git diff -- file.py",
        "git log -5",
        "git push origin main",
        "git commit -m 'mention git push --force and pip install'",
        "git switch feature/new",
        "git checkout -b feature/new",
        "git branch --delete merged",
        "git reset --soft HEAD~1",
        "git restore --staged -- file.py",
        "git clean -ndx",
        "git clean --dry-run -f",
        "uv add requests",
        "uv remove requests",
        "uv sync",
        "uv run pytest",
        "uv tool run ruff check .",
        "uv run python scripts/setup_check.py",
        "uv run python -m pytest",
        "uv run python -I scripts/copilot_command_guard.py",
        "uv --directory . run python --version",
        "env TEST=1 uv run python --version",
        "bash -lc 'uv run python --version'",
        "echo 'python3 --version'",
        "printf '%s\\n' 'git push --force; pip install requests'",
        'echo ";" git push --force',
        "echo '# pip install requests'",
        "echo pip install requests",
        "command -v pip",
        "command -pv pip",
        "env TEST=1 git status",
        "git status # git push --force",
        "git status && uv run pytest",
    ],
)
def test_preserves_default_permissions(command):
    assert run_guard({"toolName": "bash", "toolArgs": {"command": command}}) is None


def test_json_encoded_arguments_and_nested_working_directory():
    decision = run_guard(
        {"toolName": "bash", "toolArgs": json.dumps({"command": "uv pip list"})},
        cwd=ROOT / "src",
    )
    assert decision["permissionDecision"] == "deny"


@pytest.mark.parametrize(
    "payload",
    [
        None,
        {},
        {"toolName": "bash"},
        {"toolName": "bash", "toolArgs": "invalid JSON"},
        {"toolName": "bash", "toolArgs": {"command": None}},
        {"toolName": "bash", "toolArgs": {"command": "echo 'unterminated"}},
        {"toolName": "bash", "toolArgs": {"command": "x" * 100_001}},
    ],
)
def test_malformed_input_is_denied(payload):
    decision = run_guard(payload)
    assert decision["permissionDecision"] == "deny"
    assert "could not inspect" in decision["permissionDecisionReason"]


def test_unrelated_tool_is_untouched():
    assert run_guard({"toolName": "view", "toolArgs": {"path": "pip"}}) is None


def test_hook_configuration_invocation():
    config = json.loads((ROOT / ".github/hooks/command-guard.json").read_text())
    assert config["version"] == 1
    (hook,) = config["hooks"]["preToolUse"]
    assert hook["type"] == "command"
    assert hook["bash"] == "uv run python -I scripts/copilot_command_guard.py"
    assert hook["timeoutSec"] == 5
    result = subprocess.run(
        hook["bash"],
        shell=True,
        cwd=ROOT / hook["cwd"],
        input=json.dumps(
            {"toolName": "bash", "toolArgs": {"command": "pip --version"}}
        ),
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stderr == ""
    assert json.loads(result.stdout)["permissionDecision"] == "deny"
