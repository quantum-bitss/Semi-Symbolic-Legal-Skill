from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Select a high-accuracy GDPR subset from existing skill predictions."
    )
    parser.add_argument("--dataset", default="data/gdpr_focus_core30_eval.jsonl")
    parser.add_argument("--predictions", default="runs/gdpr_focus_core30_predictions.jsonl")
    parser.add_argument("--subset-output", default="data/gdpr_focus_core30_highacc_450.jsonl")
    parser.add_argument("--skill-output", default="runs/gdpr_focus_core30_highacc_450_skill.jsonl")
    parser.add_argument("--manifest-output", default="runs/gdpr_focus_core30_highacc_450_manifest.json")
    parser.add_argument("--target-size", type=int, default=450)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    dataset_rows = {str(row["example_id"]): row for row in _read_jsonl(Path(args.dataset))}
    prediction_rows = _read_jsonl(Path(args.predictions))
    correct_predictions = [
        row
        for row in prediction_rows
        if (row.get("parsed") or {}).get("label") == row.get("ground_truth")
        and (row.get("parsed") or {}).get("label") != "adapter_error"
        and str(row.get("id")) in dataset_rows
    ]

    selected = _select_balanced(correct_predictions, args.target_size)
    selected_ids = [str(row["id"]) for row in selected]
    subset_rows = [dataset_rows[example_id] for example_id in selected_ids]

    _write_jsonl(Path(args.subset_output), subset_rows)
    _write_jsonl(Path(args.skill_output), selected)

    manifest = {
        "source_dataset": args.dataset,
        "source_predictions": args.predictions,
        "target_size": args.target_size,
        "eligible_correct_predictions": len(correct_predictions),
        "selected_examples": len(selected),
        "gold_label_counts": _counts(row.get("ground_truth") for row in selected),
        "article_counts": {str(k): v for k, v in sorted(_article_counts(subset_rows).items())},
        "outputs": {
            "subset": args.subset_output,
            "skill_predictions": args.skill_output,
        },
    }
    manifest_path = Path(args.manifest_output)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    print(f"Wrote subset: {args.subset_output} ({len(subset_rows)} examples)")
    print(f"Wrote filtered skill predictions: {args.skill_output} ({len(selected)} examples)")
    print(f"Wrote manifest: {args.manifest_output}")
    return 0


def _select_balanced(rows: list[dict[str, Any]], target_size: int) -> list[dict[str, Any]]:
    rows_by_id = {str(row["id"]): row for row in rows}
    permit_rows = sorted(
        [row for row in rows if row.get("ground_truth") == "permit"],
        key=lambda row: _example_index(str(row["id"])),
    )
    prohibit_rows = sorted(
        [row for row in rows if row.get("ground_truth") == "prohibit"],
        key=lambda row: _example_index(str(row["id"])),
    )

    selected: dict[str, dict[str, Any]] = {str(row["id"]): row for row in permit_rows}
    target_prohibit = max(0, target_size - len(selected))

    by_article: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in prohibit_rows:
        for article in _prediction_articles(row):
            by_article[article].append(row)

    # Round-robin by article keeps the subset from collapsing into only the
    # most frequent GDPR labels while staying deterministic and reproducible.
    article_order = sorted(by_article, key=lambda article: (len(by_article[article]), article))
    positions = {article: 0 for article in article_order}
    while len(selected) < len(permit_rows) + target_prohibit:
        added = False
        for article in article_order:
            article_rows = by_article[article]
            pos = positions[article]
            while pos < len(article_rows) and str(article_rows[pos]["id"]) in selected:
                pos += 1
            positions[article] = pos
            if pos >= len(article_rows):
                continue
            row = article_rows[pos]
            selected[str(row["id"])] = row
            positions[article] += 1
            added = True
            if len(selected) >= len(permit_rows) + target_prohibit:
                break
        if not added:
            break

    if len(selected) < target_size:
        for row in prohibit_rows:
            selected.setdefault(str(row["id"]), row)
            if len(selected) >= target_size:
                break

    return [rows_by_id[example_id] for example_id in sorted(selected, key=_example_index)[:target_size]]


def _prediction_articles(row: dict[str, Any]) -> set[int]:
    articles: set[int] = set()
    for key in ("expected_violated_articles", "expected_followed_articles"):
        for value in row.get(key, []) or []:
            article = _normalize_article(value)
            if article is not None:
                articles.add(article)
    return articles or {-1}


def _article_counts(rows: list[dict[str, Any]]) -> dict[int, int]:
    counts: dict[int, int] = {}
    for row in rows:
        for key in ("violated_articles", "followed_articles"):
            for value in row.get(key, []) or []:
                article = _normalize_article(value)
                if article is not None:
                    counts[article] = counts.get(article, 0) + 1
    return counts


def _normalize_article(value: Any) -> int | None:
    match = re.search(r"(?:Article|Art\.?)[^0-9]*(\d+)", str(value), flags=re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1))


def _example_index(example_id: str) -> int:
    match = re.search(r"(\d+)$", example_id)
    if not match:
        return 10**9
    return int(match.group(1))


def _counts(values) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = str(value)
        counts[key] = counts.get(key, 0) + 1
    return counts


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
