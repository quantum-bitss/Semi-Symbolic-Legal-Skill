from __future__ import annotations

import json
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
PARENT_DIR = CURRENT_DIR.parent
if str(PARENT_DIR) not in sys.path:
    sys.path.insert(0, str(PARENT_DIR))

from wrappers.common import classify_adapter_error, error_payload, normalize_prediction
from wrappers.openai_responses_client import call_responses_json, load_schema


PREDICTION_SCHEMA = CURRENT_DIR / "prediction_schema.json"


def main() -> int:
    prompt = sys.stdin.read()
    try:
        prediction = call_responses_json(
            prompt=prompt,
            schema=load_schema(PREDICTION_SCHEMA),
            schema_name="privaci_prediction",
            instructions="Return only the requested structured JSON judgment.",
        )
        prediction = normalize_prediction(prediction)
    except Exception as exc:  # pragma: no cover - adapter boundary
        reason = f"OpenAI API wrapper failure: {exc}"
        prediction = error_payload(reason, classify_adapter_error(reason))

    sys.stdout.write(json.dumps(prediction, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
