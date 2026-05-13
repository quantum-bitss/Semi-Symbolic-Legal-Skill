from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


BASELINES = (
    {
        "name": "no_skill",
        "skill_file": "skills/no_skill.md",
        "retrieval_db": "",
    },
    {
        "name": "rag_only",
        "skill_file": "skills/no_skill.md",
        "retrieval_db": "knowledge/gdpr_reference_db.jsonl",
    },
    {
        "name": "skill_only",
        "skill_file": "skills/gdpr_compliance_skill.md",
        "retrieval_db": "",
    },
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run GDPR baseline experiments and summarize the results."
    )
    parser.add_argument("--dataset", default="teapotlid/PrivaCI-Bench_cases")
    parser.add_argument("--domain", default="GDPR")
    parser.add_argument("--adapter", default="shell")
    parser.add_argument(
        "--agent-command",
        default="python3 wrappers/codex_wrapper.py",
        help="Command used by the shell adapter.",
    )
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--output-dir", default="runs/gdpr_baselines")
    parser.add_argument("--retrieval-top-k", type=int, default=3)
    return parser.parse_args()


def run_command(cmd: list[str]) -> None:
    completed = subprocess.run(cmd, text=True, check=False)
    if completed.returncode != 0:
        raise RuntimeError(f"Command failed with code {completed.returncode}: {' '.join(cmd)}")


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for baseline in BASELINES:
        prediction_path = output_dir / f"{baseline['name']}.jsonl"
        summary_path = output_dir / f"{baseline['name']}.summary.json"

        bench_cmd = [
            "python3",
            "bench_runner.py",
            "--dataset",
            args.dataset,
            "--domain",
            args.domain,
            "--adapter",
            args.adapter,
            "--agent-command",
            args.agent_command,
            "--skill-file",
            baseline["skill_file"],
            "--limit",
            str(args.limit),
            "--offset",
            str(args.offset),
            "--output",
            str(prediction_path),
        ]
        if baseline["retrieval_db"]:
            bench_cmd.extend(
                [
                    "--retrieval-db",
                    baseline["retrieval_db"],
                    "--retrieval-top-k",
                    str(args.retrieval_top_k),
                ]
            )

        run_command(bench_cmd)
        run_command(
            [
                "python3",
                "score.py",
                "--input",
                str(prediction_path),
                "--summary-output",
                str(summary_path),
                "--show-errors",
                "0",
            ]
        )

        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        rows.append(
            {
                "baseline": baseline["name"],
                "examples": summary["num_examples"],
                "label_accuracy": summary["label_accuracy"],
                "violated_f1": summary["article_metrics"]["violated_articles"]["f1"],
                "combined_article_f1": summary["article_metrics"]["combined"]["f1"],
                "invalid_labels": summary["invalid_label_count"],
            }
        )

    markdown_table = build_markdown_table(rows)
    table_path = output_dir / "summary_table.md"
    table_path.write_text(markdown_table, encoding="utf-8")
    print(markdown_table)
    print(f"\nSaved summary table to {table_path}")
    return 0


def build_markdown_table(rows: list[dict]) -> str:
    header = (
        "| Baseline | Examples | Label Accuracy | Violated Article F1 | Combined Article F1 | Invalid Labels |\n"
        "|---|---:|---:|---:|---:|---:|"
    )
    body = []
    for row in rows:
        body.append(
            "| {baseline} | {examples} | {label_accuracy:.4f} | {violated_f1:.4f} | "
            "{combined_article_f1:.4f} | {invalid_labels} |".format(**row)
        )
    return "\n".join([header] + body)


if __name__ == "__main__":
    raise SystemExit(main())
