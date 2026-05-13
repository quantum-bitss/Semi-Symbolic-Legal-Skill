from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from datasets import load_dataset


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a GDPR subset targeting specific violated articles plus negatives."
    )
    parser.add_argument("--dataset", default="teapotlid/PrivaCI-Bench_cases")
    parser.add_argument("--domain", default="GDPR")
    parser.add_argument("--articles", nargs="+", required=True)
    parser.add_argument("--positive-per-article", type=int, default=2)
    parser.add_argument("--negative-count", type=int, default=2)
    parser.add_argument("--output", required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    split = load_dataset(args.dataset)[args.domain]

    selected: list[dict] = []
    seen_indices: set[int] = set()

    for article in args.articles:
        added = 0
        for index, record in enumerate(split):
            if index in seen_indices:
                continue
            if _record_has_article(record, article):
                selected.append(_with_metadata(record, args.domain, len(selected)))
                seen_indices.add(index)
                added += 1
                if added >= args.positive_per_article:
                    break

    negative_added = 0
    article_set = set(args.articles)
    for index, record in enumerate(split):
        if index in seen_indices:
            continue
        if not (article_set & _record_article_set(record)):
            selected.append(_with_metadata(record, args.domain, len(selected)))
            seen_indices.add(index)
            negative_added += 1
            if negative_added >= args.negative_count:
                break

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        for row in selected:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")

    print(f"Wrote {len(selected)} examples to {output_path}")
    return 0


def _with_metadata(record, domain: str, index: int) -> dict:
    row = dict(record)
    row["domain"] = domain
    row["example_id"] = f"{domain}-article-subset-{index}"
    return row


def _record_has_article(record: dict, target_article: str) -> bool:
    return target_article in _record_article_set(record)


def _record_article_set(record: dict) -> set[str]:
    articles: set[str] = set()
    for label in record.get("violated_articles", []) or []:
        articles.update(_extract_main_articles(label))
    return articles


def _extract_main_articles(label: str) -> set[str]:
    text = str(label)
    articles: set[str] = set()

    for match in re.finditer(r"\bArticles\s+([^A-Za-z\n;]*)", text, flags=re.IGNORECASE):
        for number in re.findall(r"(?<!\()\b\d{1,2}\b", match.group(1)):
            articles.add(f"Article {int(number)}")

    for match in re.finditer(r"\b(?:Article|Art\.)\s+(\d{1,2})", text, flags=re.IGNORECASE):
        articles.add(f"Article {int(match.group(1))}")

    return articles


if __name__ == "__main__":
    raise SystemExit(main())
