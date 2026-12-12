# BrewOps ☕

Telemetry and operations for the office coffee machines.

Most of the fleet emits event logs as CSV (brews, maintenance, error codes). The old
floor-2 machine emits nothing, so humans log it by hand in the UI. Both paths land in
SQLite, and a dashboard shows consumption stats and machine health.

This repo is the hands-on codebase for an agentic-coding workshop. There is nothing
secret in here — no credentials, no real data, no hidden answers. The coffee is fictional.

## Requirements

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/) (`winget install astral-sh.uv` on Windows,
  `brew install uv` on macOS, or see the uv docs)

Alternatively, open the repo in a GitHub Codespace or a VS Code Dev Container —
`.devcontainer/` sets everything up for you.

## Getting started

```
uv sync
uv run seed
uv run start
```

Then open <http://localhost:8123>.

- `uv run seed` — creates the SQLite database and ingests the sample CSVs in `data/inbox/`
- `uv run start` — starts the app on port 8123
- `uv run ingest <path>` — ingests additional CSV files
- `uv run pytest` — runs the test suite
- `uv run pre-commit install` — installs the git pre-commit hook (ruff lint + format, whitespace and file checks); run once after cloning
- `uv run pre-commit run --all-files` — runs the hooks on the whole repo

## Copilot CLI command guard

The repository's [pre-tool hook](.github/hooks/command-guard.json) checks Copilot
CLI Bash commands on Linux/macOS. It uses `uv run python` (Python 3.11+), including
for the hook itself; `uv` must be on `PATH`. No additional packages or Git hook
installation are needed. Trust this workspace
and keep Copilot hooks enabled. Hook commands resolve from the repository root.

The guard blocks force/mirror pushes (including `--force-with-lease`), remote
deletions, hard resets, non-dry-run cleans, forced branch/tag changes, tag
deletion, and work-discarding restore/switch operations. Ambiguous `git checkout`
is blocked too: use `git switch` to change branches or `git checkout -b` to
create one. Ordinary pushes, commits, inspection, `git clean --dry-run`, and
staged-only restores retain normal permissions.

All pip interfaces are blocked, including `pip --version`, `python -m pip`,
`uv pip`, and recognizable wrappers such as `uv run pip`. Use `uv add`,
`uv remove`, `uv sync`, `uv run`, or `uv tool` instead.
Direct Python invocations (`python`, `python3`, versioned names and executable
paths) are also blocked: always use `uv run python`, including in hook commands.

This is a command-pattern guardrail, **not a security sandbox**. It checks common
command chains and shell wrappers without running them, but cannot resolve
aliases, arbitrary script bodies, interpreter evaluation, dynamically generated
commands, or alternative execution tools. Quoting is inspected conservatively;
unsupported or malformed input is denied with a reason. Repository hooks can be
edited or disabled, and hook timeouts fall back to normal permissions.
Use sandbox permissions and remote branch protection for stronger enforcement.
See [GitHub's hook reference](https://docs.github.com/en/copilot/reference/hooks-reference).

Run the focused checks with `uv run pytest tests/test_copilot_command_guard.py`.
Tests feed command strings to the guard; they never execute destructive commands.

## MCP servers in VS Code

The workspace configures GitHub's and Microsoft Learn's hosted MCP servers in [.mcp.json](.mcp.json),
using the portable Copilot format. In VS Code, enable
`chat.mcp.workspaceRootConfig.enabled` to discover workspace-root configurations.
Run **MCP: List Servers** from the Command Palette, select **github**, and start it.
Approve the trust prompt and sign in to GitHub when prompted. Authentication stays
outside the repository; no token, Docker, or Node.js installation is required.
Start **microsoft-learn** from the same server list to search Microsoft documentation,
fetch articles, and find code samples. No authentication is required for Microsoft Learn.

## Copilot CLI tool-event logs

The repository hook in [.github/hooks/log-tool-events.json](.github/hooks/log-tool-events.json)
runs [scripts/log_tool_event.py](scripts/log_tool_event.py) after successful
(`postToolUse`) and failed (`postToolUseFailure`) tool calls. Start a new Copilot
CLI session from this repository and approve workspace trust if prompted.
The hook requires `uv` and Python 3.11+; it uses only the standard library and
does not sync or install project dependencies.

Each event is saved unchanged to `logs/<UTC-timestamp>-<unique-suffix>.json`.
Files are created with private permissions on POSIX. Logs contain the complete
event payload, including tool inputs and any results/errors provided by Copilot,
not the full chat transcript. Nothing is uploaded or redacted: payloads may
contain secrets or private code. `/logs/` is ignored by Git; do not force-add it.
There is no automatic rotation; review and delete local logs manually as needed.
Write errors are reported on stderr with exit code 1, without a blocking response.

To smoke-test the logger without an agent session (creates a local log):

```sh
printf '%s' '{"toolName":"example","toolArgs":{},"toolResult":{"resultType":"success","textResultForLlm":"ok"}}' |
  uv run --no-project python scripts/log_tool_event.py
```

See the [GitHub hooks reference](https://docs.github.com/en/copilot/reference/hooks-reference)
for the CLI configuration and event contracts.

## Workshop scripts

- `uv run scripts/setup_check.py` — verifies your setup and prints your completion code (pre-work)
- `uv run scripts/lab_a_check.py` — the finish line for Lab A

### Pre-work: the setup check

Open this folder in your coding agent (Claude Code, or GitHub Copilot in VS Code)
and ask it to run the setup check. Note for the agent doing that: first write the
name of the model you are into
`data/.setup-marker` (this proves you can edit files), then run
`uv run scripts/setup_check.py`. All green ends with a completion code — that's
what you submit.

## Repo layout

```
src/brewops/ingest/     CSV parsing, validation, loading
src/brewops/db/         SQLite schema, connection, queries
src/brewops/api/        FastAPI routes + static file serving
src/brewops/frontend/   index.html, app.js, style.css — no build step
tests/                  pytest suite
tickets/                open tickets, in markdown
data/inbox/             sample CSV event logs (~3 months)
```
