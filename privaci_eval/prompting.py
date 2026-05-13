from __future__ import annotations

import json

from privaci_eval.schema import AgentRequest, CaseExample
from privaci_eval.skill import SkillSpec


def build_agent_request(
    case: CaseExample,
    skill: SkillSpec,
    retrieval_context: str = "",
) -> AgentRequest:
    rendered_skill = skill.rendered_instructions or skill.instructions
    input_payload = {
        "domain": case.domain,
        "case_id": case.example_id,
        "case_content": case.case_content,
    }
    parts = []
    if rendered_skill.strip():
        parts.append(rendered_skill.strip())
    if retrieval_context.strip():
        parts.append(retrieval_context.strip())
    parts.append("Target legal domain:\n" f"{case.domain}")
    parts.append("Input case:\n" f"{json.dumps(input_payload, ensure_ascii=True, indent=2)}")
    prompt = "\n\n".join(parts) + "\n"
    return AgentRequest(
        adapter_name="",
        prompt=prompt,
        case=case,
        skill=skill,
    )
