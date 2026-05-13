from __future__ import annotations

import argparse
import json
from pathlib import Path

from privaci_eval.adapters import build_adapter
from privaci_eval.dataset import load_cases
from privaci_eval.prompting import build_agent_request
from privaci_eval.retrieval import format_retrieval_context, retrieve_context
from privaci_eval.skill import SkillSpec, load_skill
from privaci_eval.skill_runtime import render_skill


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a PrivaCI-style benchmark harness against an agent adapter."
    )
    parser.add_argument(
        "--dataset",
        default="teapotlid/PrivaCI-Bench_cases",
        help="Hugging Face dataset name or local dataset path.",
    )
    parser.add_argument(
        "--domain",
        required=True,
        help="Dataset split / legal domain, e.g. GDPR, HIPAA, AI_ACT, ACLU.",
    )
    parser.add_argument(
        "--adapter",
        default="mock",
        help="Agent adapter name.",
    )
    parser.add_argument(
        "--agent-command",
        default="",
        help="Command used by the shell adapter. The full prompt is sent to stdin.",
    )
    parser.add_argument(
        "--skill-file",
        default="skills/legal_privacy_skill.md",
        help="Path to the skill prompt file.",
    )
    parser.add_argument(
        "--skill-hook-command",
        default="",
        help=(
            "Optional command that receives skill+case JSON on stdin and returns "
            "JSON with a rendered_instructions field."
        ),
    )
    parser.add_argument(
        "--retrieval-db",
        default="",
        help="Optional JSONL retrieval database used to inject retrieved legal context.",
    )
    parser.add_argument(
        "--retrieval-top-k",
        type=int,
        default=3,
        help="How many retrieved legal references to inject when --retrieval-db is set.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum number of examples to run.",
    )
    parser.add_argument(
        "--offset",
        type=int,
        default=0,
        help="Start index inside the selected split.",
    )
    parser.add_argument(
        "--output",
        default="runs/output.jsonl",
        help="Path to the JSONL output file.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    skill: SkillSpec = load_skill(args.skill_file)
    adapter = build_adapter(args.adapter, agent_command=args.agent_command)
    cases = load_cases(args.dataset, args.domain, offset=args.offset, limit=args.limit)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as handle:
        for case in cases:
            rendered_skill = render_skill(
                skill=skill,
                case=case,
                hook_command=args.skill_hook_command,
            )
            retrieval_hits = []
            retrieval_context = ""
            if args.retrieval_db:
                retrieval_hits = retrieve_context(
                    case=case,
                    db_path=args.retrieval_db,
                    top_k=args.retrieval_top_k,
                )
                retrieval_context = format_retrieval_context(retrieval_hits)

            request = build_agent_request(
                case=case,
                skill=rendered_skill,
                retrieval_context=retrieval_context,
            )
            response = adapter.run(request)

            row = {
                "id": case.example_id,
                "domain": case.domain,
                "ground_truth": case.gold_label,
                "expected_followed_articles": case.followed_articles,
                "expected_violated_articles": case.violated_articles,
                "skill_name": rendered_skill.name,
                "skill_source_path": rendered_skill.source_path,
                "skill_metadata": rendered_skill.metadata or {},
                "retrieval_db": args.retrieval_db,
                "retrieval_hits": [
                    {
                        "ref_id": hit.ref_id,
                        "article": hit.article,
                        "title": hit.title,
                        "score": hit.score,
                    }
                    for hit in retrieval_hits
                ],
                "prompt": request.prompt,
                "adapter": response.adapter_name,
                "raw_text": response.raw_text,
                "parsed": response.parsed,
            }
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")

    print(f"Wrote {len(cases)} predictions to {output_path}")
    return 0
