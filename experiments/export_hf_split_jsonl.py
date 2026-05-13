from __future__ import annotations

import argparse
import json
from pathlib import Path

from datasets import load_dataset


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export one Hugging Face dataset split to JSONL.")
    parser.add_argument("--dataset", default="teapotlid/PrivaCI-Bench_cases")
    parser.add_argument("--domain", default="GDPR")
    parser.add_argument("--output", required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    split = load_dataset(args.dataset)[args.domain]
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as handle:
        for index, record in enumerate(split):
            row = dict(record)
            row.setdefault("domain", args.domain)
            row.setdefault("example_id", f"{args.domain}-{index}")
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")

    print(f"Wrote {len(split)} examples to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
