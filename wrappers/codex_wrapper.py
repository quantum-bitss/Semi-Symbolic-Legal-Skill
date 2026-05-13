from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
PARENT_DIR = CURRENT_DIR.parent
if str(PARENT_DIR) not in sys.path:
    sys.path.insert(0, str(PARENT_DIR))

from wrappers.common import classify_adapter_error, error_payload, extract_prediction, run_agent_command

DEFAULT_SCHEMA_PATH = CURRENT_DIR / "prediction_schema.json"


def build_default_command() -> str:
    schema_path = DEFAULT_SCHEMA_PATH.resolve()
    cwd = Path.cwd().resolve()
    return (
        "codex exec - "
        "-m gpt-5.4 "
        "--skip-git-repo-check "
        "--sandbox read-only "
        "--color never "
        "--output-schema "
        f"{shell_quote(str(schema_path))} "
        "--cd "
        f"{shell_quote(str(cwd))}"
    )


def shell_quote(value: str) -> str:
    return "'" + value.replace("'", "'\"'\"'") + "'"


def main() -> int:
    prompt = sys.stdin.read()
    command = os.environ.get("CODEX_CMD", "").strip() or build_default_command()

    with tempfile.NamedTemporaryFile("r+", suffix=".json", delete=True) as output_file:
        command_with_output = (
            f"{command} --output-last-message {shell_quote(output_file.name)}"
        )
        returncode, stdout, stderr = run_agent_command(
            command=command_with_output,
            prompt=prompt,
        )
        output_file.seek(0)
        final_message = output_file.read().strip()

    if returncode != 0:
        reason = f"Codex command failed with code {returncode}. stderr: {stderr}"
        sys.stdout.write(
            json.dumps(
                error_payload(reason, classify_adapter_error(reason)),
                ensure_ascii=True,
            )
        )
        return 0

    try:
        prediction = extract_prediction(final_message or stdout)
    except ValueError as exc:
        prediction = error_payload(f"Codex output parse failure: {exc}")
    sys.stdout.write(json.dumps(prediction, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
