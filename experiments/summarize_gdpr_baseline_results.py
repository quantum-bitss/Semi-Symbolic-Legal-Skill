from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Summarize GDPR baseline result JSON files.")
    parser.add_argument("--output", default="runs/gdpr_highacc_450_baselines/summary_table.md")
    parser.add_argument("summaries", nargs="+")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rows = []
    for item in args.summaries:
        name, path = _split_summary_arg(item)
        summary = json.loads(Path(path).read_text(encoding="utf-8"))
        rows.append(
            {
                "baseline": name,
                "examples": summary["num_examples"],
                "label_accuracy": summary["label_accuracy"],
                "violated_f1": summary["article_metrics"]["violated_articles"]["f1"],
                "followed_f1": summary["article_metrics"]["followed_articles"]["f1"],
                "combined_f1": summary["article_metrics"]["combined"]["f1"],
                "invalid_labels": summary["invalid_label_count"],
            }
        )

    table = _format_table(rows)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(table + "\n", encoding="utf-8")
    print(table)
    print(f"\nSaved summary table to {output_path}")
    return 0


def _split_summary_arg(value: str) -> tuple[str, str]:
    if "=" in value:
        name, path = value.split("=", 1)
        return name, path
    path = Path(value)
    return path.stem.replace(".summary", ""), value


def _format_table(rows: list[dict]) -> str:
    lines = [
        "| Baseline | Examples | Label Acc. | Violated F1 | Followed F1 | Combined F1 | Invalid |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {baseline} | {examples} | {label_accuracy:.4f} | {violated_f1:.4f} | "
            "{followed_f1:.4f} | {combined_f1:.4f} | {invalid_labels} |".format(**row)
        )
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
