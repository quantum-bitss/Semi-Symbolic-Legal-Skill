from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CaseExample:
    example_id: str
    domain: str
    case_content: str
    norm_type: str
    sender: list[str]
    sender_role: list[str]
    recipient: list[str]
    recipient_role: list[str]
    subject: list[str]
    subject_role: list[str]
    information_type: list[str]
    consent_form: str
    purpose: str
    followed_articles: list[str]
    violated_articles: list[str]
    gold_label: str


@dataclass(frozen=True)
class SkillSpec:
    name: str
    instructions: str
    source_path: str
    rendered_instructions: str | None = None
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class AgentRequest:
    adapter_name: str
    prompt: str
    case: CaseExample
    skill: SkillSpec


@dataclass(frozen=True)
class AgentResponse:
    adapter_name: str
    raw_text: str
    parsed: dict[str, Any] | None
