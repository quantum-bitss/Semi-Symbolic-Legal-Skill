from __future__ import annotations

from pathlib import Path

from privaci_eval.schema import SkillSpec


def load_skill(path: str) -> SkillSpec:
    skill_path = Path(path)
    if not skill_path.exists():
        raise FileNotFoundError(f"Skill file not found: {skill_path}")
    instructions = skill_path.read_text(encoding="utf-8").strip()
    return SkillSpec(
        name=skill_path.stem,
        instructions=instructions,
        source_path=str(skill_path.resolve()),
    )
