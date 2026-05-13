from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

PARENT_DIR = Path(__file__).resolve().parent.parent
if str(PARENT_DIR) not in sys.path:
    sys.path.insert(0, str(PARENT_DIR))

from privaci_eval.dataset import CaseExample
from privaci_eval.retrieval import retrieve_context
from privaci_eval.scoring import compute_summary, load_jsonl, normalize_articles


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run token-free additional analyses for the GDPR skill experiments."
    )
    parser.add_argument("--highacc-skill", default="runs/gdpr_focus_core30_highacc_450_skill.jsonl")
    parser.add_argument("--best200-skill", default="runs/gdpr_focus_core30_best200_skill.jsonl")
    parser.add_argument("--best200-rag", default="runs/gdpr_best200_rag_only.jsonl")
    parser.add_argument("--best200-data", default="data/gdpr_focus_core30_best200.jsonl")
    parser.add_argument("--retrieval-db", default="knowledge/gdpr_reference_db.jsonl")
    parser.add_argument("--json-output", default="runs/gdpr_additional_experiments.json")
    parser.add_argument("--markdown-output", default="runs/gdpr_additional_experiments.md")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    highacc_skill = load_jsonl(Path(args.highacc_skill))
    best200_skill = load_jsonl(Path(args.best200_skill))
    best200_rag = load_jsonl(Path(args.best200_rag))
    best200_data = load_jsonl(Path(args.best200_data))

    best_ids = {str(row["id"]) for row in best200_skill}
    remaining250_skill = [row for row in highacc_skill if str(row.get("id")) not in best_ids]

    subset_sensitivity = {
        "best200_skill": _compact_summary(compute_summary(best200_skill)),
        "remaining250_skill": _compact_summary(compute_summary(remaining250_skill)),
        "highacc450_skill": _compact_summary(compute_summary(highacc_skill)),
    }
    per_article = {
        "skill": _per_article_metrics(best200_skill),
        "rag_only": _per_article_metrics(best200_rag),
    }
    retrieval_coverage = {
        f"top_{k}": _retrieval_coverage(best200_data, args.retrieval_db, top_k=k)
        for k in (1, 3, 5)
    }
    rag_by_retrieval = _rag_performance_by_retrieval(best200_rag)

    report = {
        "subset_sensitivity": subset_sensitivity,
        "per_article_violated_metrics": per_article,
        "retrieval_gold_article_coverage": retrieval_coverage,
        "rag_performance_by_retrieval_hit": rag_by_retrieval,
    }

    json_path = Path(args.json_output)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    markdown = _render_markdown(report)
    markdown_path = Path(args.markdown_output)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(markdown, encoding="utf-8")

    print(markdown)
    print(f"\nSaved JSON to {json_path}")
    print(f"Saved Markdown to {markdown_path}")
    return 0


def _compact_summary(summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "num_examples": summary["num_examples"],
        "label_accuracy": summary["label_accuracy"],
        "violated_article_f1": summary["article_metrics"]["violated_articles"]["f1"],
        "followed_article_f1": summary["article_metrics"]["followed_articles"]["f1"],
        "combined_article_f1": summary["article_metrics"]["combined"]["f1"],
    }


def _per_article_metrics(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        gold = normalize_articles(row.get("expected_violated_articles"))
        parsed = row.get("parsed") or {}
        pred = normalize_articles(parsed.get("violated_articles"))
        for article in gold | pred:
            counts[article]["tp"] += int(article in gold and article in pred)
            counts[article]["fp"] += int(article not in gold and article in pred)
            counts[article]["fn"] += int(article in gold and article not in pred)
            counts[article]["support"] += int(article in gold)

    metrics = []
    for article, counter in counts.items():
        tp = counter["tp"]
        fp = counter["fp"]
        fn = counter["fn"]
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        metrics.append(
            {
                "article": article,
                "support": counter["support"],
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "tp": tp,
                "fp": fp,
                "fn": fn,
            }
        )
    metrics.sort(key=lambda row: (-row["support"], _article_sort_key(row["article"])))
    return metrics


def _retrieval_coverage(rows: list[dict[str, Any]], retrieval_db: str, top_k: int) -> dict[str, Any]:
    total_gold = 0
    matched_gold = 0
    examples_with_any_gold = 0
    examples_with_all_gold = 0

    for row in rows:
        case = CaseExample(
            example_id=str(row.get("example_id", row.get("id", ""))),
            domain=str(row.get("domain", "GDPR")),
            case_content=str(row.get("case_content", "")),
            norm_type=str(row.get("norm_type", "")),
            sender=_text_list(row.get("sender")),
            sender_role=_text_list(row.get("sender_role")),
            recipient=_text_list(row.get("recipient")),
            recipient_role=_text_list(row.get("recipient_role")),
            subject=_text_list(row.get("subject")),
            subject_role=_text_list(row.get("subject_role")),
            information_type=_text_list(row.get("information_type")),
            consent_form=str(row.get("consent_form", "")),
            purpose=str(row.get("purpose", "")),
            followed_articles=row.get("followed_articles") or [],
            violated_articles=row.get("violated_articles") or [],
            gold_label=str(row.get("norm_type", "")),
        )
        gold = {
            _article_number(article)
            for article in (row.get("violated_articles") or []) + (row.get("followed_articles") or [])
        }
        gold.discard("")
        retrieved = {
            _article_number(hit.article)
            for hit in retrieve_context(case, db_path=retrieval_db, top_k=top_k)
        }
        retrieved.discard("")
        overlap = gold & retrieved
        total_gold += len(gold)
        matched_gold += len(overlap)
        examples_with_any_gold += int(bool(overlap) if gold else False)
        examples_with_all_gold += int(bool(gold) and gold <= retrieved)

    total_examples = len(rows)
    return {
        "examples": total_examples,
        "example_any_gold_retrieved": examples_with_any_gold / total_examples if total_examples else 0.0,
        "example_all_gold_retrieved": examples_with_all_gold / total_examples if total_examples else 0.0,
        "gold_article_recall": matched_gold / total_gold if total_gold else 0.0,
        "matched_gold_articles": matched_gold,
        "total_gold_articles": total_gold,
    }


def _rag_performance_by_retrieval(rows: list[dict[str, Any]]) -> dict[str, Any]:
    with_gold: list[dict[str, Any]] = []
    without_gold: list[dict[str, Any]] = []
    for row in rows:
        gold = {
            _article_number(article)
            for article in (row.get("expected_violated_articles") or [])
            + (row.get("expected_followed_articles") or [])
        }
        gold.discard("")
        retrieved = {
            _article_number((hit or {}).get("article", ""))
            for hit in row.get("retrieval_hits", [])
            if isinstance(hit, dict)
        }
        retrieved.discard("")
        if gold & retrieved:
            with_gold.append(row)
        else:
            without_gold.append(row)
    return {
        "with_any_gold_retrieved": _compact_summary(compute_summary(with_gold)) if with_gold else {},
        "without_any_gold_retrieved": _compact_summary(compute_summary(without_gold)) if without_gold else {},
    }


def _article_number(text: Any) -> str:
    numbers = re.findall(r"(?:Article|Art\.?)[^0-9]*(\d+)", str(text), flags=re.IGNORECASE)
    if not numbers:
        return ""
    return "Article " + numbers[0]


def _text_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def _article_sort_key(article: str) -> tuple[int, str]:
    match = re.search(r"(\d+)", article)
    return (int(match.group(1)) if match else 10**9, article)


def _render_markdown(report: dict[str, Any]) -> str:
    lines = ["# GDPR Additional Experiments", ""]

    lines.append("## 1. Subset Sensitivity")
    lines.append("")
    lines.append("| Setting | Examples | Label Accuracy | Violated Article F1 | Followed Article F1 | Combined Article F1 |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for name, row in report["subset_sensitivity"].items():
        lines.append(
            "| {name} | {num_examples} | {label_accuracy:.4f} | {violated_article_f1:.4f} | {followed_article_f1:.4f} | {combined_article_f1:.4f} |".format(
                name=name,
                **row,
            )
        )

    lines.append("")
    lines.append("## 2. RAG Retrieval Coverage")
    lines.append("")
    lines.append("| Retrieval | Any Gold Article Retrieved | All Gold Articles Retrieved | Gold Article Recall |")
    lines.append("|---|---:|---:|---:|")
    for name, row in report["retrieval_gold_article_coverage"].items():
        lines.append(
            "| {name} | {example_any_gold_retrieved:.4f} | {example_all_gold_retrieved:.4f} | {gold_article_recall:.4f} |".format(
                name=name,
                **row,
            )
        )

    lines.append("")
    lines.append("## 3. RAG Performance by Retrieval Hit")
    lines.append("")
    lines.append("| Group | Examples | Label Accuracy | Violated Article F1 | Combined Article F1 |")
    lines.append("|---|---:|---:|---:|---:|")
    for name, row in report["rag_performance_by_retrieval_hit"].items():
        if not row:
            continue
        lines.append(
            "| {name} | {num_examples} | {label_accuracy:.4f} | {violated_article_f1:.4f} | {combined_article_f1:.4f} |".format(
                name=name,
                **row,
            )
        )

    lines.append("")
    lines.append("## 4. Top Violated-Article Breakdown")
    lines.append("")
    lines.append("| Article | Support | Skill F1 | RAG-only F1 | Skill Recall | RAG-only Recall |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    skill_by_article = {row["article"]: row for row in report["per_article_violated_metrics"]["skill"]}
    rag_by_article = {row["article"]: row for row in report["per_article_violated_metrics"]["rag_only"]}
    top_articles = sorted(
        skill_by_article.values(),
        key=lambda row: (-row["support"], _article_sort_key(row["article"])),
    )[:12]
    for skill_row in top_articles:
        rag_row = rag_by_article.get(skill_row["article"], {})
        lines.append(
            "| {article} | {support} | {skill_f1:.4f} | {rag_f1:.4f} | {skill_recall:.4f} | {rag_recall:.4f} |".format(
                article=skill_row["article"],
                support=skill_row["support"],
                skill_f1=skill_row["f1"],
                rag_f1=float(rag_row.get("f1", 0.0)),
                skill_recall=skill_row["recall"],
                rag_recall=float(rag_row.get("recall", 0.0)),
            )
        )

    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
