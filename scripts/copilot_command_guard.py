"""Inspect Copilot CLI Bash calls without executing their contents."""

import json
import re
import shlex
import sys
from pathlib import PurePosixPath

PIP_REASON = "Pip interfaces are blocked. Use uv add/remove/sync/run/tool instead."
GIT_REASON = "Destructive Git command blocked. Use non-destructive Git operations."
SEPARATORS = ";&|()\n"
VALUE_OPTIONS = {
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--directory",
    "--project",
    "--python",
    "--with",
    "--with-editable",
    "--with-requirements",
    "--from",
    "--package",
    "-u",
    "--unset",
    "--chdir",
    "-a",
    "-g",
    "--user",
    "--group",
    "-n",
}


def operands(args: list[str], value_options: set[str]) -> list[str]:
    """Skip leading options when locating a subcommand or wrapped executable."""
    while args and args[0].startswith("-") and args[0] != "-":
        option, *args = args
        if option == "--":
            break
        if option in value_options:
            if not args:
                raise ValueError(f"Missing value for {option}")
            args = args[1:]
    return args


def has_option(args: list[str], long: str, short: str = "") -> bool:
    for arg in args:
        if arg == "--":
            break
        if arg.split("=", 1)[0] == long:
            return True
        if short and arg.startswith("-") and not arg.startswith("--"):
            if any(letter in arg[1:] for letter in short):
                return True
    return False


def inspect_git(args: list[str]) -> str | None:
    args = operands(args, {"-C", "-c", "--git-dir", "--work-tree", "--namespace"})
    if not args:
        return None
    command, *args = args
    if command == "push":
        if any(
            has_option(args, option, short)
            for option, short in (
                ("--force", "f"),
                ("--force-with-lease", ""),
                ("--force-if-includes", ""),
                ("--mirror", ""),
                ("--delete", "d"),
            )
        ):
            return GIT_REASON
        if any(arg.startswith(("+", ":")) for arg in args):
            return GIT_REASON
    elif command == "reset" and has_option(args, "--hard"):
        return GIT_REASON
    elif command == "clean":
        if not has_option(args, "--dry-run", "n") or "--no-dry-run" in args:
            return GIT_REASON
    elif command == "branch":
        if has_option(args, "--force", "Df"):
            return GIT_REASON
    elif command == "tag":
        if has_option(args, "--delete", "d") or has_option(args, "--force", "f"):
            return GIT_REASON
    elif command == "checkout":
        # A single operand can be a branch OR a path: use switch instead.
        if (
            not has_option(args, "--branch", "b")
            or any(
                has_option(args, option, short)
                for option, short in (
                    ("--force", "fB"),
                    ("--detach", ""),
                    ("--orphan", ""),
                )
            )
            or "--" in args
        ):
            return (
                "Ambiguous/destructive checkout blocked. Use git switch or checkout -b."
            )
    elif command == "restore":
        if not has_option(args, "--staged", "S") or has_option(args, "--worktree", "W"):
            return GIT_REASON
    elif command == "switch":
        if (
            has_option(args, "--discard-changes", "f")
            or has_option(args, "--force-create", "C")
            or has_option(args, "--force")
        ):
            return GIT_REASON
    return None


def inspect_words(words: list[str], depth: int) -> str | None:
    uv_run = False
    while words:
        executable = PurePosixPath(words[0]).name
        args = words[1:]
        if re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*=.*", words[0]) or executable in {
            "if",
            "then",
            "elif",
            "do",
            "!",
            "{",
            "}",
        }:
            words = args
        elif executable in {"env", "command", "exec", "nohup", "sudo", "nice"}:
            if executable == "command":
                for arg in args:
                    if not arg.startswith("-") or arg == "--":
                        break
                    if not arg.startswith("--") and any(
                        flag in arg[1:] for flag in "vV"
                    ):
                        return None
            if executable == "env":
                for index, arg in enumerate(args):
                    if arg in {"-S", "--split-string"}:
                        if index + 1 >= len(args):
                            raise ValueError("Missing env split string")
                        return inspect_command(
                            shlex.join(
                                shlex.split(args[index + 1]) + args[index + 2 :]
                            ),
                            depth + 1,
                        )
                    if arg.startswith("--split-string="):
                        return inspect_command(
                            shlex.join(
                                shlex.split(arg.split("=", 1)[1]) + args[index + 1 :]
                            ),
                            depth + 1,
                        )
            value_options = (
                VALUE_OPTIONS - {"-n"} if executable == "sudo" else VALUE_OPTIONS
            )
            words = operands(args, value_options)
        elif executable in {"uv", "uvx"}:
            args = operands(args, VALUE_OPTIONS)
            if executable == "uv" and args and args[0] == "pip":
                return PIP_REASON
            if executable == "uvx":
                words = args
            elif args[:2] == ["tool", "run"]:
                words = operands(args[2:], VALUE_OPTIONS)
            elif args[:1] == ["run"]:
                uv_run = True
                words = operands(args[1:], VALUE_OPTIONS)
            else:
                return None
        elif executable in {"bash", "sh", "zsh", "dash"}:
            for index, arg in enumerate(args):
                if arg.startswith("-") and not arg.startswith("--") and "c" in arg:
                    if index + 1 >= len(args):
                        raise ValueError("Missing shell command")
                    return inspect_command(args[index + 1], depth + 1)
            return None
        elif re.fullmatch(r"pip(?:\d+(?:\.\d+)*)?", executable):
            return PIP_REASON
        elif re.fullmatch(r"python(?:\d+(?:\.\d+)*)?", executable):
            if not uv_run:
                return "Direct Python invocation blocked. Use uv run python instead."
            index = 0
            while index < len(args):
                arg = args[index]
                if arg in {"-c", "--"} or not arg.startswith("-"):
                    break
                if arg in {"-W", "-X"}:
                    index += 2
                    continue
                module_option = re.fullmatch(r"-[bBdEiIOPqRsSuvVx]*m(.*)", arg)
                if module_option:
                    module = module_option[1]
                    if not module and index + 1 < len(args):
                        module = args[index + 1]
                    if module == "pip" or module.startswith("pip."):
                        return PIP_REASON
                    break
                index += 1
            return None
        elif executable == "git":
            return inspect_git(args)
        else:
            return None
    return None


def inspect_command(command: str, depth: int = 0) -> str | None:
    if depth > 8:
        raise ValueError("Shell nesting exceeds inspection limit")
    # Keep quotes until after splitting operators, so quoted ";" stays data.
    lexer = shlex.shlex(command, posix=False, punctuation_chars=SEPARATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    words: list[str] = []
    comment = False
    for token in lexer:
        if comment:
            if "\n" not in token:
                continue
            comment = False
            token = "\n"
        elif token.startswith("#"):
            comment = True
            continue
        if all(char in SEPARATORS for char in token):
            reason = inspect_words(words, depth)
            if reason:
                return reason
            words = []
        else:
            decoded = shlex.split(token)
            if len(decoded) != 1:
                raise ValueError("Unsupported shell word")
            words.append(decoded[0])
            if len(words) > 2048:
                raise ValueError("Command exceeds inspection word limit")
    return inspect_words(words, depth)


def main() -> None:
    reason = None
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict) or not isinstance(
            payload.get("toolName"), str
        ):
            raise ValueError("Expected a native preToolUse payload with toolName")
        if payload["toolName"] != "bash":
            return
        args = payload.get("toolArgs")
        if isinstance(args, str):
            args = json.loads(args)
        if not isinstance(args, dict) or not isinstance(args.get("command"), str):
            raise ValueError("Expected Bash toolArgs.command to be a string")
        if len(args["command"]) > 100_000:
            raise ValueError("Command exceeds inspection size limit")
        reason = inspect_command(args["command"])
    except ValueError as error:
        reason = f"Command guard could not inspect input: {error}"
    if reason:
        print(
            json.dumps(
                {
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            )
        )


if __name__ == "__main__":
    main()
