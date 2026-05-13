from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


# Phase 1 + Phase 2.3 core/high-value articles. Phase 2.4 added narrow hooks
# for the remaining rare articles, but they are not the best quota-efficient
# target for a 500-800 example evaluation.
FOCUS_ARTICLES = {
    5,
    6,
    7,
    8,
    9,
    12,
    13,
    14,
    15,
    16,
    17,
    21,
    22,
    24,
    25,
    26,
    27,
    28,
    30,
    31,
    32,
    33,
    34,
    35,
    37,
    38,
    39,
    44,
    45,
    46,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a quota-efficient GDPR focus subset and reuse finished predictions."
    )
    parser.add_argument("--dataset", default="data/gdpr_full.jsonl")
    parser.add_argument("--subset-output", default="data/gdpr_focus_core30_eval.jsonl")
    parser.add_argument("--todo-output", default="data/gdpr_focus_core30_todo.jsonl")
    parser.add_argument("--reused-output", default="runs/gdpr_focus_core30_reused.jsonl")
    parser.add_argument("--manifest-output", default="runs/gdpr_focus_core30_manifest.json")
    parser.add_argument("--per-article-quota", type=int, default=60)
    parser.add_argument("--rare-threshold", type=int, default=50)
    parser.add_argument(
        "--prediction-dir",
        action="append",
        default=[],
        help="Directory containing batch_*.jsonl prediction files. Later directories take priority.",
    )
    parser.add_argument(
        "--prediction-file",
        action="append",
        default=[],
        help="Prediction JSONL file. Later files take priority.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    records = _read_jsonl(Path(args.dataset))
    subset = _build_focus_subset(
        records,
        per_article_quota=args.per_article_quota,
        rare_threshold=args.rare_threshold,
    )
    subset_ids = {str(row["example_id"]) for row in subset}

    predictions = _load_reusable_predictions(args.prediction_dir, args.prediction_file)
    reused = [predictions[example_id] for example_id in _ordered_ids(subset) if example_id in predictions]
    reused_ids = {str(row["id"]) for row in reused}
    todo = [row for row in subset if str(row["example_id"]) not in reused_ids]

    _write_jsonl(Path(args.subset_output), subset)
    _write_jsonl(Path(args.reused_output), reused)
    _write_jsonl(Path(args.todo_output), todo)

    article_counts = _article_counts(subset)
    manifest = {
        "dataset": args.dataset,
        "focus_articles": sorted(FOCUS_ARTICLES),
        "selection": {
            "rare_threshold": args.rare_threshold,
            "per_article_quota": args.per_article_quota,
            "subset_examples": len(subset),
            "reused_predictions": len(reused),
            "todo_examples": len(todo),
        },
        "article_example_counts": {str(k): article_counts[k] for k in sorted(article_counts)},
        "outputs": {
            "subset": args.subset_output,
            "reused_predictions": args.reused_output,
            "todo": args.todo_output,
        },
        "prediction_sources": {
            "dirs": args.prediction_dir,
            "files": args.prediction_file,
        },
        "skipped_prediction_ids_not_in_subset": len(set(predictions) - subset_ids),
    }
    manifest_path = Path(args.manifest_output)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    print(f"Wrote focus subset: {args.subset_output} ({len(subset)} examples)")
    print(f"Wrote reused predictions: {args.reused_output} ({len(reused)} examples)")
    print(f"Wrote todo dataset: {args.todo_output} ({len(todo)} examples)")
    print(f"Wrote manifest: {args.manifest_output}")
    return 0


def _build_focus_subset(records: list[dict[str, Any]], per_article_quota: int, rare_threshold: int) -> list[dict[str, Any]]:
    eligible = [row for row in records if _record_articles(row) & FOCUS_ARTICLES]
    selected: dict[str, dict[str, Any]] = {}

    for article in sorted(FOCUS_ARTICLES):
        article_rows = [row for row in eligible if article in _record_articles(row)]
        if len(article_rows) <= rare_threshold:
            for row in article_rows:
                selected[str(row["example_id"])] = row

    for article in sorted(FOCUS_ARTICLES):
        article_rows = sorted(
            [row for row in eligible if article in _record_articles(row)],
            key=lambda row: _example_index(str(row["example_id"])),
        )
        current = sum(1 for row in selected.values() if article in _record_articles(row))
        for row in article_rows:
            if current >= per_article_quota:
                break
            example_id = str(row["example_id"])
            if example_id not in selected:
                selected[example_id] = row
                current += 1

    return sorted(selected.values(), key=lambda row: _example_index(str(row["example_id"])))


def _load_reusable_predictions(prediction_dirs: list[str], prediction_files: list[str]) -> dict[str, dict[str, Any]]:
    predictions: dict[str, dict[str, Any]] = {}
    paths: list[Path] = []
    for directory in prediction_dirs:
        paths.extend(sorted(Path(directory).glob("batch_*.jsonl")))
    paths.extend(Path(path) for path in prediction_files)

    for path in paths:
        if not path.exists():
            continue
        for row in _read_jsonl(path):
            parsed = row.get("parsed") or {}
            if parsed.get("label") == "adapter_error":
                continue
            example_id = str(row.get("id", ""))
            if example_id:
                predictions[example_id] = row
    return predictions


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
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


def _ordered_ids(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row["example_id"]) for row in rows]


def _record_articles(row: dict[str, Any]) -> set[int]:
    articles: set[int] = set()
    for key in ("violated_articles", "followed_articles"):
        for value in row.get(key, []) or []:
            article = _normalize_article(value)
            if article is not None:
                articles.add(article)
    return articles


def _article_counts(rows: list[dict[str, Any]]) -> dict[int, int]:
    counts: dict[int, int] = {}
    for row in rows:
        for article in _record_articles(row) & FOCUS_ARTICLES:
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


if __name__ == "__main__":
    raise SystemExit(main())
