import json
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path


def main() -> int:
    output: Path | None = None
    try:
        payload = sys.stdin.buffer.read()
        if not isinstance(json.loads(payload), dict):
            raise ValueError("hook input must be a JSON object")

        logs = Path(__file__).resolve().parents[1] / "logs"
        logs.mkdir(exist_ok=True)
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f"{timestamp}-", suffix=".json", dir=logs, delete=False
        ) as stream:
            output = Path(stream.name)
            stream.write(payload)
        return 0
    except (OSError, ValueError) as error:
        print(f"Copilot tool-event logging failed: {error}", file=sys.stderr)
        if output is not None:
            try:
                output.unlink(missing_ok=True)
            except OSError as cleanup_error:
                print(
                    f"Could not remove incomplete log {output}: {cleanup_error}",
                    file=sys.stderr,
                )
        return 1


if __name__ == "__main__":
    sys.exit(main())
