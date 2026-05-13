from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

PARENT_DIR = Path(__file__).resolve().parent.parent
if str(PARENT_DIR) not in sys.path:
    sys.path.insert(0, str(PARENT_DIR))

from wrappers.common import classify_adapter_error, is_fatal_adapter_error


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run GDPR rule-wrapper evaluation in resumable batches.")
    parser.add_argument("--dataset", default="data/gdpr_full.jsonl")
    parser.add_argument("--domain", default="GDPR")
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--start-offset", type=int, default=0)
    parser.add_argument("--max-examples", type=int, default=0, help="0 means all examples in the JSONL.")
    parser.add_argument("--run-dir", default="runs/gdpr_full_rule_batches")
    parser.add_argument("--combined-output", default="runs/gdpr_full_rule.jsonl")
    parser.add_argument("--summary-output", default="runs/gdpr_full_rule.summary.json")
    parser.add_argument("--force", action="store_true", help="Rerun existing batch files.")
    parser.add_argument(
        "--allow-fatal-adapter-errors",
        action="store_true",
        help="Continue even if a batch contains quota/auth/session adapter errors.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    dataset_path = Path(args.dataset)
    total = _count_jsonl(dataset_path)
    if args.max_examples > 0:
        total = min(total, args.start_offset + args.max_examples)

    run_dir = Path(args.run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    for offset in range(args.start_offset, total, args.batch_size):
        limit = min(args.batch_size, total - offset)
        batch_path = run_dir / f"batch_{offset:05d}_{offset + limit:05d}.jsonl"
        if batch_path.exists() and _count_jsonl(batch_path) == limit and not args.force:
            if not args.allow_fatal_adapter_errors:
                fatal = _find_fatal_adapter_error(batch_path)
                if fatal is not None:
                    case_id, error_type, reason = fatal
                    raise SystemExit(
                        "Existing complete batch contains a fatal adapter error in "
                        f"{batch_path} ({case_id}, {error_type}). "
                        "Rerun from this offset in a clean run directory after fixing access/quota.\n"
                        f"{_shorten(reason, 1200)}"
                    )
            print(f"Skipping complete batch {offset}:{offset + limit}", flush=True)
            continue

        command = [
            sys.executable,
            "bench_runner.py",
            "--dataset",
            str(dataset_path),
            "--domain",
            args.domain,
            "--adapter",
            "shell",
            "--agent-command",
            "python3 wrappers/gdpr_rule_wrapper.py",
            "--skill-file",
            "skills/no_skill.md",
            "--limit",
            str(limit),
            "--offset",
            str(offset),
            "--output",
            str(batch_path),
        ]
        print(f"Running batch {offset}:{offset + limit}", flush=True)
        subprocess.run(command, check=True)
        if not args.allow_fatal_adapter_errors:
            fatal = _find_fatal_adapter_error(batch_path)
            if fatal is not None:
                case_id, error_type, reason = fatal
                raise SystemExit(
                    "Stopping after fatal adapter error in "
                    f"{batch_path} ({case_id}, {error_type}).\n"
                    f"{_shorten(reason, 1200)}"
                )

    combined_path = Path(args.combined_output)
    combined_path.parent.mkdir(parents=True, exist_ok=True)
    _combine_batches(run_dir, combined_path)
    print(f"Wrote combined predictions to {combined_path}", flush=True)

    subprocess.run(
        [
            sys.executable,
            "score.py",
            "--input",
            str(combined_path),
            "--summary-output",
            args.summary_output,
        ],
        check=True,
    )
    return 0


def _count_jsonl(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def _combine_batches(run_dir: Path, output_path: Path) -> None:
    with output_path.open("w", encoding="utf-8") as output:
        for batch_path in sorted(run_dir.glob("batch_*.jsonl")):
            with batch_path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    if line.strip():
                        # Validate as JSON while combining so partial/corrupt lines fail early.
                        json.loads(line)
                        output.write(line)


def _find_fatal_adapter_error(path: Path) -> tuple[str, str, str] | None:
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            record = json.loads(line)
            parsed = record.get("parsed") or {}
            if parsed.get("label") != "adapter_error":
                continue
            reason = str(parsed.get("reasoning", ""))
            error_type = str(parsed.get("error_type") or classify_adapter_error(reason))
            if is_fatal_adapter_error(error_type):
                return str(record.get("id", "unknown")), error_type, reason
    return None


def _shorten(text: str, limit: int) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."


if __name__ == "__main__":
    raise SystemExit(main())
