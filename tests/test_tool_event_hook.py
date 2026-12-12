import io
import json
import re
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def hook_repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    shutil.copyfile(
        ROOT / "scripts/log_tool_event.py", repo / "scripts/log_tool_event.py"
    )
    return repo


def run_logger(repo, payload, cwd=None):
    return subprocess.run(
        [sys.executable, str(repo / "scripts/log_tool_event.py")],
        input=payload,
        capture_output=True,
        cwd=cwd or repo,
        check=False,
    )


@pytest.mark.parametrize("event", ["postToolUse", "postToolUseFailure"])
def test_configured_hook_preserves_complete_payload(hook_repo, event):
    config = json.loads((ROOT / ".github/hooks/log-tool-events.json").read_text())
    assert config["version"] == 1
    assert set(config["hooks"]) == {"postToolUse", "postToolUseFailure"}
    (entry,) = config["hooks"][event]
    assert entry["type"] == "command"
    assert entry["timeoutSec"] == 10
    assert entry["powershell"] == entry["bash"]
    payload = {
        "sessionId": "synthetic",
        "timestamp": 1234567890,
        "cwd": "/not-the-output-directory",
        "toolName": "example",
        "toolArgs": {"text": "caf\u00e9\nsecond line"},
        "unknown": [True, None, {"nested": "preserve"}],
    }
    if event == "postToolUse":
        payload["toolResult"] = {"resultType": "success", "textResultForLlm": "ok"}
    else:
        payload["error"] = "synthetic failure"
    raw = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode()
    result = subprocess.run(
        entry["bash"],
        shell=True,
        cwd=hook_repo / entry["cwd"],
        input=raw,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == result.stderr == b""
    (output,) = (hook_repo / "logs").glob("*.json")
    assert re.fullmatch(r"\d{8}T\d{6}\.\d{6}Z-[\w-]+\.json", output.name)
    assert output.read_bytes() == raw
    if sys.platform != "win32":
        assert stat.S_IMODE(output.stat().st_mode) == 0o600


def test_concurrent_calls_are_unique_and_independent_of_cwd(hook_repo, tmp_path):
    payloads = [json.dumps({"index": index}).encode() for index in range(12)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(
            pool.map(lambda raw: run_logger(hook_repo, raw, tmp_path), payloads)
        )
    assert all(result.returncode == 0 for result in results)
    outputs = list((hook_repo / "logs").glob("*.json"))
    assert len(outputs) == len(payloads)
    assert {output.read_bytes() for output in outputs} == set(payloads)
    assert not (tmp_path / "logs").exists()


@pytest.mark.parametrize(
    "payload", [b"", b"{invalid", b"[]", b"null", b'{"bad":"\xff"}']
)
def test_invalid_input_reports_nonblocking_error(hook_repo, payload):
    result = run_logger(hook_repo, payload)
    assert result.returncode == 1
    assert result.stdout == b""
    assert b"Copilot tool-event logging failed:" in result.stderr
    assert not (hook_repo / "logs").exists()


def test_write_failure_reports_nonblocking_error(hook_repo):
    (hook_repo / "logs").write_text("not a directory")
    result = run_logger(hook_repo, b'{"toolName":"example"}')
    assert result.returncode == 1
    assert result.stdout == b""
    assert b"Copilot tool-event logging failed:" in result.stderr
    assert (hook_repo / "logs").read_text() == "not a directory"


def test_partial_file_is_removed_on_write_failure(hook_repo, monkeypatch, capsys):
    create_file = tempfile.NamedTemporaryFile

    def failing_file(**kwargs):
        stream = create_file(**kwargs)
        write = stream.write

        def partial_write(payload):
            write(payload[:1])
            raise OSError("synthetic disk failure")

        stream.write = partial_write
        return stream

    monkeypatch.setattr(tempfile, "NamedTemporaryFile", failing_file)
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b'{"example":true}')))
    namespace = runpy.run_path(str(hook_repo / "scripts/log_tool_event.py"))
    assert namespace["main"]() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "synthetic disk failure" in captured.err
    assert list((hook_repo / "logs").iterdir()) == []
