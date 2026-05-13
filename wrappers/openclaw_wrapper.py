from __future__ import annotations

import json
import os
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
PARENT_DIR = CURRENT_DIR.parent
if str(PARENT_DIR) not in sys.path:
    sys.path.insert(0, str(PARENT_DIR))

from wrappers.common import error_payload, extract_prediction, run_agent_command


def main() -> int:
    prompt = sys.stdin.read()
    command = os.environ.get("OPENCLAW_CMD", "").strip()

    if not command:
        sys.stdout.write(
            json.dumps(
                error_payload(
                    "OPENCLAW_CMD is not configured. Set it to the OpenClaw CLI command "
                    "that reads the full prompt from stdin and prints a JSON answer."
                ),
                ensure_ascii=True,
            )
        )
        return 0

    returncode, stdout, stderr = run_agent_command(command=command, prompt=prompt)
    if returncode != 0:
        sys.stdout.write(
            json.dumps(
                error_payload(
                    f"OpenClaw command failed with code {returncode}. stderr: {stderr}"
                ),
                ensure_ascii=True,
            )
        )
        return 0

    try:
        prediction = extract_prediction(stdout)
    except ValueError as exc:
        prediction = error_payload(f"OpenClaw output parse failure: {exc}")
    sys.stdout.write(json.dumps(prediction, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
