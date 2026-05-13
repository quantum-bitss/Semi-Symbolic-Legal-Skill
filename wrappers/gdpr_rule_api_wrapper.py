from __future__ import annotations

import json
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
PARENT_DIR = CURRENT_DIR.parent
if str(PARENT_DIR) not in sys.path:
    sys.path.insert(0, str(PARENT_DIR))

from privaci_eval.gdpr_rule_engine import aggregate_decision, evaluate_rules
from wrappers.common import classify_adapter_error, error_payload, normalize_prediction
from wrappers.gdpr_rule_wrapper import (
    FACT_EXTRACTION_SKILL,
    FACT_SCHEMA,
    build_extraction_prompt,
    extract_case_payload,
    maybe_write_debug_facts,
)
from wrappers.openai_responses_client import call_responses_json, load_schema


def main() -> int:
    prompt = sys.stdin.read()
    try:
        case_payload = extract_case_payload(prompt)
    except ValueError as exc:
        sys.stdout.write(json.dumps(error_payload(f"Could not parse case payload: {exc}"), ensure_ascii=True))
        return 0

    try:
        facts = call_responses_json(
            prompt=build_extraction_prompt(case_payload),
            schema=load_schema(FACT_SCHEMA),
            schema_name="gdpr_fact_record",
            instructions="Extract the GDPR fact record according to the supplied skill and schema.",
        )
        hits = evaluate_rules(facts)
        maybe_write_debug_facts(facts, hits)
        prediction = normalize_prediction(aggregate_decision(facts, hits))
    except Exception as exc:  # pragma: no cover - adapter boundary
        reason = f"GDPR rule API pipeline failure: {exc}"
        prediction = error_payload(reason, classify_adapter_error(reason))

    sys.stdout.write(json.dumps(prediction, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
