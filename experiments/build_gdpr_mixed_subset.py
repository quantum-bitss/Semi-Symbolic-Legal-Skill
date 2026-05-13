from __future__ import annotations

import argparse
import json
from pathlib import Path

from datasets import load_dataset


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a mixed-label GDPR subset from PrivaCI-Bench."
    )
    parser.add_argument("--dataset", default="teapotlid/PrivaCI-Bench_cases")
    parser.add_argument("--domain", default="GDPR")
    parser.add_argument("--per-label", type=int, default=3)
    parser.add_argument("--output", default="data/gdpr_mixed_eval.jsonl")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    split = load_dataset(args.dataset)[args.domain]

    buckets: dict[str, list[dict]] = {}
    for record in split:
        label = str(record["norm_type"])
        bucket = buckets.setdefault(label, [])
        if len(bucket) < args.per_label:
            bucket.append(record)
        if all(len(items) >= args.per_label for items in buckets.values()) and len(buckets) >= 2:
            break

    selected = []
    for label in sorted(buckets):
        selected.extend(buckets[label][: args.per_label])

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        for index, record in enumerate(selected):
            row = dict(record)
            row["domain"] = args.domain
            row["example_id"] = f"{args.domain}-mixed-{index}"
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")

    print(f"Wrote {len(selected)} examples to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
