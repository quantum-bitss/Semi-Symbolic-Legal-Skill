from __future__ import annotations

import json
import subprocess
from typing import Any

from privaci_eval.schema import CaseExample, SkillSpec


def render_skill(
    skill: SkillSpec,
    case: CaseExample,
    hook_command: str = "",
) -> SkillSpec:
    hook = hook_command.strip()
    if not hook:
        return SkillSpec(
            name=skill.name,
            instructions=skill.instructions,
            source_path=skill.source_path,
            rendered_instructions=skill.instructions,
            metadata=skill.metadata,
        )

    payload = {
        "skill": {
            "name": skill.name,
            "source_path": skill.source_path,
            "instructions": skill.instructions,
            "metadata": skill.metadata or {},
        },
        "case": {
            "example_id": case.example_id,
            "domain": case.domain,
            "case_content": case.case_content,
            "gold_label": case.gold_label,
            "followed_articles": case.followed_articles,
            "violated_articles": case.violated_articles,
        },
    }

    completed = subprocess.run(
        hook,
        input=json.dumps(payload, ensure_ascii=True),
        text=True,
        shell=True,
        capture_output=True,
        check=False,
    )

    if completed.returncode != 0:
        raise RuntimeError(
            "Skill hook command failed with code "
            f"{completed.returncode}: {completed.stderr.strip()}"
        )

    stdout = completed.stdout.strip()
    if not stdout:
        raise RuntimeError("Skill hook command returned empty output.")

    try:
        rendered = json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "Skill hook output must be valid JSON."
        ) from exc

    instructions = _extract_rendered_instructions(rendered)
    metadata = rendered.get("metadata", {}) if isinstance(rendered, dict) else {}
    return SkillSpec(
        name=skill.name,
        instructions=skill.instructions,
        source_path=skill.source_path,
        rendered_instructions=instructions,
        metadata=metadata if isinstance(metadata, dict) else {},
    )


def _extract_rendered_instructions(value: Any) -> str:
    if not isinstance(value, dict):
        raise RuntimeError("Skill hook output must be a JSON object.")
    rendered = value.get("rendered_instructions", "")
    if not isinstance(rendered, str) or not rendered.strip():
        raise RuntimeError(
            "Skill hook output must contain a non-empty 'rendered_instructions' string."
        )
    return rendered.strip()
