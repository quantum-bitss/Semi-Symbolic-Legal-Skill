from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any


VALID_LABELS = ("permit", "prohibit", "not_related")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Score prediction JSONL files produced by bench_runner.py."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to a JSONL predictions file.",
    )
    parser.add_argument(
        "--summary-output",
        default="",
        help="Optional path to save the computed summary JSON.",
    )
    parser.add_argument(
        "--show-errors",
        type=int,
        default=5,
        help="How many sample errors to print.",
    )
    return parser.parse_args()


def normalize_label(value: Any) -> str:
    if value is None:
        return ""
    normalized = str(value).strip().lower().replace(" ", "_")
    if normalized == "not related":
        return "not_related"
    return normalized


def normalize_articles(values: Any) -> set[str]:
    if values is None:
        return set()
    if not isinstance(values, list):
        values = [values]
    normalized = set()
    for item in values:
        text = normalize_article(str(item).strip())
        if text:
            normalized.add(text)
    return normalized


def normalize_article(value: str) -> str:
    text = value.strip()
    if not text:
        return ""
    match = re.search(r"\bArticle\s+(\d+)(?:\s*\(\s*(\d+)\s*\))?(?:\s*\(\s*([a-z])\s*\))?", text, re.IGNORECASE)
    if not match:
        return text
    number, paragraph, point = match.groups()
    if paragraph and point:
        return f"Article {number}({paragraph})({point})"
    if paragraph:
        return f"Article {number}({paragraph})"
    return f"Article {number}"


def safe_parsed_label(record: dict[str, Any]) -> str:
    parsed = record.get("parsed") or {}
    if isinstance(parsed, dict):
        return normalize_label(parsed.get("label"))
    return ""


def safe_parsed_articles(record: dict[str, Any], key: str) -> set[str]:
    parsed = record.get("parsed") or {}
    if isinstance(parsed, dict):
        return normalize_articles(parsed.get(key))
    return set()


def f1_from_counts(tp: int, fp: int, fn: int) -> dict[str, float]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at line {line_no}: {exc}") from exc
    return rows


def compute_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    correct = 0
    invalid_label_count = 0

    followed_tp = followed_fp = followed_fn = 0
    violated_tp = violated_fp = violated_fn = 0
    combined_tp = combined_fp = combined_fn = 0

    confusion: Counter[tuple[str, str]] = Counter()
    label_gold_counts: Counter[str] = Counter()
    label_pred_counts: Counter[str] = Counter()
    sample_errors: list[dict[str, Any]] = []

    for row in rows:
        gold_label = normalize_label(row.get("ground_truth"))
        pred_label = safe_parsed_label(row)

        label_gold_counts[gold_label] += 1
        label_pred_counts[pred_label] += 1
        confusion[(gold_label, pred_label)] += 1

        if pred_label not in VALID_LABELS:
            invalid_label_count += 1
        if pred_label == gold_label:
            correct += 1
        elif len(sample_errors) < 100:
            sample_errors.append(
                {
                    "id": row.get("id"),
                    "domain": row.get("domain"),
                    "gold_label": gold_label,
                    "pred_label": pred_label,
                    "expected_violated_articles": row.get("expected_violated_articles", []),
                    "pred_violated_articles": sorted(safe_parsed_articles(row, "violated_articles")),
                }
            )

        gold_followed = normalize_articles(row.get("expected_followed_articles"))
        pred_followed = safe_parsed_articles(row, "followed_articles")
        followed_tp += len(gold_followed & pred_followed)
        followed_fp += len(pred_followed - gold_followed)
        followed_fn += len(gold_followed - pred_followed)

        gold_violated = normalize_articles(row.get("expected_violated_articles"))
        pred_violated = safe_parsed_articles(row, "violated_articles")
        violated_tp += len(gold_violated & pred_violated)
        violated_fp += len(pred_violated - gold_violated)
        violated_fn += len(gold_violated - pred_violated)

        gold_combined = {f"followed::{a}" for a in gold_followed} | {
            f"violated::{a}" for a in gold_violated
        }
        pred_combined = {f"followed::{a}" for a in pred_followed} | {
            f"violated::{a}" for a in pred_violated
        }
        combined_tp += len(gold_combined & pred_combined)
        combined_fp += len(pred_combined - gold_combined)
        combined_fn += len(gold_combined - pred_combined)

    accuracy = correct / total if total else 0.0
    followed_metrics = f1_from_counts(followed_tp, followed_fp, followed_fn)
    violated_metrics = f1_from_counts(violated_tp, violated_fp, violated_fn)
    combined_metrics = f1_from_counts(combined_tp, combined_fp, combined_fn)

    return {
        "num_examples": total,
        "label_accuracy": accuracy,
        "invalid_label_count": invalid_label_count,
        "gold_label_distribution": dict(sorted(label_gold_counts.items())),
        "pred_label_distribution": dict(sorted(label_pred_counts.items())),
        "article_metrics": {
            "followed_articles": {
                **followed_metrics,
                "tp": followed_tp,
                "fp": followed_fp,
                "fn": followed_fn,
            },
            "violated_articles": {
                **violated_metrics,
                "tp": violated_tp,
                "fp": violated_fp,
                "fn": violated_fn,
            },
            "combined": {
                **combined_metrics,
                "tp": combined_tp,
                "fp": combined_fp,
                "fn": combined_fn,
            },
        },
        "confusion_matrix": [
            {"gold": gold, "pred": pred, "count": count}
            for (gold, pred), count in sorted(confusion.items())
        ],
        "sample_errors": sample_errors,
    }


def print_summary(summary: dict[str, Any], show_errors: int) -> None:
    print(f"Examples: {summary['num_examples']}")
    print(f"Label accuracy: {summary['label_accuracy']:.4f}")
    print(f"Invalid labels: {summary['invalid_label_count']}")

    combined = summary["article_metrics"]["combined"]
    print(
        "Article F1 (combined): "
        f"P={combined['precision']:.4f} "
        f"R={combined['recall']:.4f} "
        f"F1={combined['f1']:.4f}"
    )

    violated = summary["article_metrics"]["violated_articles"]
    print(
        "Violated article F1: "
        f"P={violated['precision']:.4f} "
        f"R={violated['recall']:.4f} "
        f"F1={violated['f1']:.4f}"
    )

    followed = summary["article_metrics"]["followed_articles"]
    print(
        "Followed article F1: "
        f"P={followed['precision']:.4f} "
        f"R={followed['recall']:.4f} "
        f"F1={followed['f1']:.4f}"
    )

    if show_errors > 0 and summary["sample_errors"]:
        print("\nSample errors:")
        for item in summary["sample_errors"][:show_errors]:
            print(
                json.dumps(
                    item,
                    ensure_ascii=True,
                    sort_keys=True,
                )
            )


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)
    rows = load_jsonl(input_path)
    summary = compute_summary(rows)
    print_summary(summary, show_errors=args.show_errors)

    if args.summary_output:
        output_path = Path(args.summary_output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(summary, ensure_ascii=True, indent=2),
            encoding="utf-8",
        )
        print(f"\nSaved summary to {output_path}")

    return 0
