from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Combine reused and newly-run GDPR focus predictions.")
    parser.add_argument("--subset", default="data/gdpr_focus_core30_eval.jsonl")
    parser.add_argument("--reused", default="runs/gdpr_focus_core30_reused.jsonl")
    parser.add_argument("--new", default="runs/gdpr_focus_core30_todo_predictions.jsonl")
    parser.add_argument(
        "--new-dir",
        action="append",
        default=[],
        help="Directory containing batch_*.jsonl files to include as new predictions.",
    )
    parser.add_argument("--output", default="runs/gdpr_focus_core30_predictions.jsonl")
    parser.add_argument("--missing-output", default="data/gdpr_focus_core30_remaining_todo.jsonl")
    parser.add_argument(
        "--allow-adapter-errors",
        action="store_true",
        help="Include adapter_error rows instead of treating them as missing.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    subset = _read_jsonl(Path(args.subset))
    predictions: dict[str, dict[str, Any]] = {}

    paths = [Path(args.reused), Path(args.new)]
    for directory in args.new_dir:
        paths.extend(sorted(Path(directory).glob("batch_*.jsonl")))

    for path in paths:
        for row in _read_jsonl(path):
            parsed = row.get("parsed") or {}
            if parsed.get("label") == "adapter_error" and not args.allow_adapter_errors:
                continue
            example_id = str(row.get("id", ""))
            if example_id:
                predictions[example_id] = row

    combined: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    for row in subset:
        example_id = str(row["example_id"])
        if example_id in predictions:
            combined.append(predictions[example_id])
        else:
            missing.append(row)

    _write_jsonl(Path(args.output), combined)
    _write_jsonl(Path(args.missing_output), missing)
    print(f"Wrote combined predictions: {args.output} ({len(combined)} examples)")
    print(f"Wrote remaining todo: {args.missing_output} ({len(missing)} examples)")
    return 0


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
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
