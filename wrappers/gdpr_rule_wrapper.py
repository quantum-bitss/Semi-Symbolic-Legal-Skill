from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
PARENT_DIR = CURRENT_DIR.parent
if str(PARENT_DIR) not in sys.path:
    sys.path.insert(0, str(PARENT_DIR))

from privaci_eval.gdpr_rule_engine import aggregate_decision, evaluate_rules
from wrappers.common import (
    classify_adapter_error,
    error_payload,
    is_fatal_adapter_error,
    normalize_prediction,
    run_agent_command,
)


FACT_EXTRACTION_SKILL = PARENT_DIR / "skills" / "gdpr_fact_extraction_skill.md"
FACT_SCHEMA = CURRENT_DIR / "gdpr_facts_schema.json"


def main() -> int:
    prompt = sys.stdin.read()
    try:
        case_payload = extract_case_payload(prompt)
    except ValueError as exc:
        sys.stdout.write(json.dumps(error_payload(f"Could not parse case payload: {exc}"), ensure_ascii=True))
        return 0

    try:
        facts = extract_facts(case_payload)
        hits = evaluate_rules(facts)
        maybe_write_debug_facts(facts, hits)
        prediction = normalize_prediction(aggregate_decision(facts, hits))
    except Exception as exc:  # pragma: no cover - defensive wrapper behavior
        reason = f"GDPR rule pipeline failure: {exc}"
        prediction = error_payload(reason, classify_adapter_error(reason))

    sys.stdout.write(json.dumps(prediction, ensure_ascii=True))
    return 0


def extract_case_payload(prompt: str) -> dict:
    marker = "Input case:"
    if marker not in prompt:
        raise ValueError("missing 'Input case:' section")
    candidate = prompt.split(marker, 1)[1].strip()
    decoder = json.JSONDecoder()
    for index, char in enumerate(candidate):
        if char != "{":
            continue
        parsed, _ = decoder.raw_decode(candidate[index:])
        if isinstance(parsed, dict) and "case_content" in parsed:
            return parsed
    raise ValueError("no case JSON found in prompt")


def extract_facts(case_payload: dict) -> dict:
    extraction_prompt = build_extraction_prompt(case_payload)
    command = os.environ.get("GDPR_EXTRACTOR_CMD", "").strip() or build_default_codex_command()
    attempts = _extractor_attempts()
    last_error = ""
    for attempt in range(1, attempts + 1):
        with tempfile.NamedTemporaryFile("r+", suffix=".json", delete=True) as output_file:
            command_with_output = (
                f"{command} --output-last-message {shell_quote(output_file.name)}"
            )
            returncode, stdout, stderr = run_agent_command(command_with_output, extraction_prompt)
            output_file.seek(0)
            final_message = output_file.read().strip()

        if returncode != 0:
            last_error = f"extractor command failed with code {returncode}: {stderr}"
            error_type = classify_adapter_error(last_error)
            if is_fatal_adapter_error(error_type) or attempt == attempts:
                raise RuntimeError(last_error)
            time.sleep(_retry_delay_seconds(attempt))
            continue

        raw = final_message or stdout
        if not raw.strip():
            last_error = "extractor command returned empty output"
            if attempt == attempts:
                raise RuntimeError(last_error)
            time.sleep(_retry_delay_seconds(attempt))
            continue

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            last_error = f"extractor output JSON parse failure: {exc}"
            if attempt == attempts:
                raise RuntimeError(last_error) from exc
            time.sleep(_retry_delay_seconds(attempt))
            continue

        if not isinstance(parsed, dict):
            last_error = "extractor output is not a JSON object"
            if attempt == attempts:
                raise RuntimeError(last_error)
            time.sleep(_retry_delay_seconds(attempt))
            continue
        return parsed

    raise RuntimeError(last_error or "extractor failed")


def _extractor_attempts() -> int:
    value = os.environ.get("GDPR_EXTRACTOR_RETRIES", "1").strip()
    try:
        retries = int(value)
    except ValueError:
        retries = 1
    return max(1, retries + 1)


def _retry_delay_seconds(attempt: int) -> float:
    value = os.environ.get("GDPR_EXTRACTOR_RETRY_DELAY", "2").strip()
    try:
        base_delay = float(value)
    except ValueError:
        base_delay = 2.0
    return max(0.0, base_delay) * attempt


def maybe_write_debug_facts(facts: dict, hits) -> None:
    debug_path = os.environ.get("GDPR_DEBUG_FACTS_FILE", "").strip()
    if not debug_path:
        return
    payload = {
        "facts": facts,
        "hits": [
            {"article": hit.article, "outcome": hit.outcome, "rationale": hit.rationale}
            for hit in hits
        ],
    }
    Path(debug_path).write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")


def build_extraction_prompt(case_payload: dict) -> str:
    skill_text = FACT_EXTRACTION_SKILL.read_text(encoding="utf-8").strip()
    return (
        f"{skill_text}\n\n"
        "Target legal domain:\nGDPR\n\n"
        "Input case:\n"
        f"{json.dumps(case_payload, ensure_ascii=True, indent=2)}\n"
    )


def build_default_codex_command() -> str:
    schema_path = FACT_SCHEMA.resolve()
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


if __name__ == "__main__":
    raise SystemExit(main())
