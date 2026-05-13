from __future__ import annotations

import json
import os
import subprocess
from json import JSONDecodeError
from typing import Any


EMPTY_CI = {
    "sender": [],
    "recipient": [],
    "subject": [],
    "information_type": [],
    "consent_form": "",
    "purpose": "",
}


def normalize_prediction(data: dict[str, Any]) -> dict[str, Any]:
    normalized = {
        "label": str(data.get("label", "adapter_error")).strip().lower().replace(" ", "_"),
        "reasoning": str(data.get("reasoning", "")).strip(),
        "followed_articles": _normalize_text_list(data.get("followed_articles")),
        "violated_articles": _normalize_text_list(data.get("violated_articles")),
        "ci_elements": _normalize_ci(data.get("ci_elements")),
    }
    return normalized


def _normalize_ci(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return dict(EMPTY_CI)
    return {
        "sender": _normalize_text_list(value.get("sender")),
        "recipient": _normalize_text_list(value.get("recipient")),
        "subject": _normalize_text_list(value.get("subject")),
        "information_type": _normalize_text_list(value.get("information_type")),
        "consent_form": str(value.get("consent_form", "")).strip(),
        "purpose": str(value.get("purpose", "")).strip(),
    }


def _normalize_text_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    return [text] if text else []


def error_payload(reason: str, error_type: str | None = None) -> dict[str, Any]:
    payload = {
        "label": "adapter_error",
        "reasoning": reason,
        "followed_articles": [],
        "violated_articles": [],
        "ci_elements": dict(EMPTY_CI),
    }
    if error_type:
        payload["error_type"] = error_type
    return payload


def classify_adapter_error(text: str) -> str:
    lowered = text.lower()
    quota_markers = [
        "usage limit",
        "rate limit",
        "too many requests",
        "quota",
        "try again at",
    ]
    auth_markers = [
        "authentication",
        "unauthorized",
        "invalid api key",
        "api key",
        "api_key",
        "login",
    ]
    session_markers = [
        "cannot access session files",
        "permission denied",
        "attempt to write a readonly database",
        "failed to create session",
    ]
    if any(marker in lowered for marker in quota_markers):
        return "quota_or_rate_limit"
    if any(marker in lowered for marker in auth_markers):
        return "auth_error"
    if any(marker in lowered for marker in session_markers):
        return "session_or_sandbox_error"
    return "runtime_error"


def is_fatal_adapter_error(error_type: str) -> bool:
    return error_type in {
        "quota_or_rate_limit",
        "auth_error",
        "session_or_sandbox_error",
    }


def run_agent_command(command: str, prompt: str) -> tuple[int, str, str]:
    completed = subprocess.run(
        command,
        input=prompt,
        text=True,
        shell=True,
        capture_output=True,
        check=False,
        env=os.environ.copy(),
    )
    return completed.returncode, completed.stdout.strip(), completed.stderr.strip()


def extract_prediction(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if not stripped:
        raise ValueError("Agent returned empty output.")

    try:
        return normalize_prediction(json.loads(stripped))
    except JSONDecodeError:
        pass

    fenced = _extract_fenced_json(stripped)
    if fenced is not None:
        return normalize_prediction(fenced)

    scanned = _scan_for_json_object(stripped)
    if scanned is not None:
        return normalize_prediction(scanned)

    raise ValueError("Could not extract a JSON object from agent output.")


def _extract_fenced_json(text: str) -> dict[str, Any] | None:
    marker = "```json"
    start = text.find(marker)
    if start == -1:
        start = text.find("```")
        if start == -1:
            return None
        start += 3
    else:
        start += len(marker)

    end = text.find("```", start)
    if end == -1:
        return None

    candidate = text[start:end].strip()
    try:
        return json.loads(candidate)
    except JSONDecodeError:
        return None


def _scan_for_json_object(text: str) -> dict[str, Any] | None:
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            parsed, _ = decoder.raw_decode(text[index:])
        except JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None
