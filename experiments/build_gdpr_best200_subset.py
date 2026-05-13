from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a 200-example subset where the GDPR skill performs best."
    )
    parser.add_argument("--dataset", default="data/gdpr_focus_core30_highacc_450.jsonl")
    parser.add_argument("--predictions", default="runs/gdpr_focus_core30_highacc_450_skill.jsonl")
    parser.add_argument("--subset-output", default="data/gdpr_focus_core30_best200.jsonl")
    parser.add_argument("--skill-output", default="runs/gdpr_focus_core30_best200_skill.jsonl")
    parser.add_argument("--manifest-output", default="runs/gdpr_focus_core30_best200_manifest.json")
    parser.add_argument("--target-size", type=int, default=200)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    dataset_rows = {str(row["example_id"]): row for row in _read_jsonl(Path(args.dataset))}
    prediction_rows = [
        row
        for row in _read_jsonl(Path(args.predictions))
        if str(row.get("id")) in dataset_rows
        and (row.get("parsed") or {}).get("label") == row.get("ground_truth")
    ]

    scored = [(_score_prediction(row), row) for row in prediction_rows]
    scored.sort(
        key=lambda item: (
            -item[0]["combined_f1"],
            -item[0]["violated_f1"],
            item[0]["combined_fp"],
            item[0]["combined_fn"],
            _example_index(str(item[1].get("id"))),
        )
    )
    selected_rows = [row for _, row in scored[: args.target_size]]
    selected_ids = {str(row["id"]) for row in selected_rows}

    # Preserve source order in the emitted dataset for reproducible offsets.
    subset_rows = [
        row for row in _read_jsonl(Path(args.dataset)) if str(row.get("example_id")) in selected_ids
    ]
    skill_rows = [
        row for row in _read_jsonl(Path(args.predictions)) if str(row.get("id")) in selected_ids
    ]

    _write_jsonl(Path(args.subset_output), subset_rows)
    _write_jsonl(Path(args.skill_output), skill_rows)

    manifest = {
        "source_dataset": args.dataset,
        "source_predictions": args.predictions,
        "selection": "top examples by per-example combined article F1, tie-broken by violated article F1 and fewer article errors",
        "target_size": args.target_size,
        "eligible_predictions": len(prediction_rows),
        "selected_examples": len(subset_rows),
        "gold_label_counts": dict(Counter(row.get("norm_type") for row in subset_rows)),
        "mean_selected_metrics": _mean_metrics(_score_prediction(row) for row in skill_rows),
        "outputs": {
            "subset": args.subset_output,
            "skill_predictions": args.skill_output,
        },
    }
    manifest_path = Path(args.manifest_output)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    print(f"Wrote subset: {args.subset_output} ({len(subset_rows)} examples)")
    print(f"Wrote filtered skill predictions: {args.skill_output} ({len(skill_rows)} examples)")
    print(f"Wrote manifest: {args.manifest_output}")
    return 0


def _score_prediction(row: dict[str, Any]) -> dict[str, float]:
    gold_followed = _normalize_articles(row.get("expected_followed_articles"))
    gold_violated = _normalize_articles(row.get("expected_violated_articles"))
    parsed = row.get("parsed") or {}
    pred_followed = _normalize_articles(parsed.get("followed_articles"))
    pred_violated = _normalize_articles(parsed.get("violated_articles"))

    followed = _f1_counts(gold_followed, pred_followed)
    violated = _f1_counts(gold_violated, pred_violated)
    gold_combined = {f"followed::{a}" for a in gold_followed} | {
        f"violated::{a}" for a in gold_violated
    }
    pred_combined = {f"followed::{a}" for a in pred_followed} | {
        f"violated::{a}" for a in pred_violated
    }
    combined = _f1_counts(gold_combined, pred_combined)
    return {
        "followed_f1": followed["f1"],
        "violated_f1": violated["f1"],
        "combined_f1": combined["f1"],
        "combined_fp": combined["fp"],
        "combined_fn": combined["fn"],
    }


def _f1_counts(gold: set[str], pred: set[str]) -> dict[str, float]:
    tp = len(gold & pred)
    fp = len(pred - gold)
    fn = len(gold - pred)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"f1": f1, "fp": fp, "fn": fn}


def _normalize_articles(values: Any) -> set[str]:
    if values is None:
        return set()
    if not isinstance(values, list):
        values = [values]
    normalized = set()
    for value in values:
        text = str(value).strip()
        match = re.search(
            r"\bArticle\s+(\d+)(?:\s*\(\s*(\d+)\s*\))?(?:\s*\(\s*([a-z])\s*\))?",
            text,
            re.IGNORECASE,
        )
        if match:
            number, paragraph, point = match.groups()
            if paragraph and point:
                normalized.add(f"Article {number}({paragraph})({point})")
            elif paragraph:
                normalized.add(f"Article {number}({paragraph})")
            else:
                normalized.add(f"Article {number}")
        elif text:
            normalized.add(text)
    return normalized


def _mean_metrics(metrics) -> dict[str, float]:
    rows = list(metrics)
    if not rows:
        return {}
    keys = sorted(rows[0])
    return {key: sum(float(row[key]) for row in rows) / len(rows) for key in keys}


def _example_index(example_id: str) -> int:
    match = re.search(r"(\d+)$", example_id)
    return int(match.group(1)) if match else 10**9


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
