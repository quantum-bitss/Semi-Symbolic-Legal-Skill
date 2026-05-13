from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

PARENT_DIR = Path(__file__).resolve().parent.parent
if str(PARENT_DIR) not in sys.path:
    sys.path.insert(0, str(PARENT_DIR))

os.environ.setdefault("MPLCONFIGDIR", "/private/tmp/matplotlib-codex")

import matplotlib.pyplot as plt

from privaci_eval.scoring import compute_summary, load_jsonl, normalize_articles


ARTICLE_FAMILIES = {
    "Principles & lawfulness": {5, 6, 7, 8, 9, 10},
    "Transparency & rights": {12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23},
    "Governance & processors": {24, 25, 26, 27, 28, 29, 30, 31},
    "Security & breach": {32, 33, 34, 35, 36},
    "DPO": {37, 38, 39},
    "International transfers": {44, 45, 46, 47, 48, 49},
    "Supervision & remedies": {58, 77, 82, 83},
    "Special contexts": {85, 89},
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Skill-centric ablations and visualizations on the GDPR best-200 set."
    )
    parser.add_argument("--skill-predictions", default="runs/gdpr_focus_core30_best200_skill.jsonl")
    parser.add_argument("--output-dir", default="runs/gdpr_skill_ablations")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rows = load_jsonl(Path(args.skill_predictions))
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    strict = compute_summary(rows)
    ablations = {
        "strict_article_and_stance": _compact_summary(strict),
        "article_id_only_ignore_stance": _set_metric_for_rows(rows, projection="article"),
        "article_family_ignore_stance": _set_metric_for_rows(rows, projection="family"),
    }
    family_metrics = _family_metrics(rows)
    count_calibration = _count_calibration(rows)
    error_family = _error_family_breakdown(rows)
    per_article = _per_article_metrics(rows)

    report = {
        "dataset": {
            "predictions": args.skill_predictions,
            "num_examples": len(rows),
        },
        "evaluation_ablations": ablations,
        "family_metrics": family_metrics,
        "article_count_calibration": count_calibration,
        "error_family_breakdown": error_family,
        "per_article_violated_metrics": per_article,
        "figures": {
            "family_f1": str(output_dir / "family_f1.pdf"),
            "count_calibration": str(output_dir / "article_count_calibration.pdf"),
            "error_family_breakdown": str(output_dir / "error_family_breakdown.pdf"),
        },
    }

    _plot_family_f1(family_metrics, output_dir / "family_f1.pdf")
    _plot_count_calibration(count_calibration, output_dir / "article_count_calibration.pdf")
    _plot_error_family(error_family, output_dir / "error_family_breakdown.pdf")

    json_path = output_dir / "skill_ablations.json"
    json_path.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    markdown = _render_markdown(report)
    markdown_path = output_dir / "skill_ablations.md"
    markdown_path.write_text(markdown, encoding="utf-8")

    print(markdown)
    print(f"\nSaved JSON to {json_path}")
    print(f"Saved Markdown to {markdown_path}")
    return 0


def _compact_summary(summary: dict[str, Any]) -> dict[str, float]:
    return {
        "label_accuracy": float(summary["label_accuracy"]),
        "violated_article_f1": float(summary["article_metrics"]["violated_articles"]["f1"]),
        "followed_article_f1": float(summary["article_metrics"]["followed_articles"]["f1"]),
        "combined_article_f1": float(summary["article_metrics"]["combined"]["f1"]),
    }


def _set_metric_for_rows(rows: list[dict[str, Any]], projection: str) -> dict[str, float]:
    tp = fp = fn = 0
    for row in rows:
        gold = _projected_combined(row, "gold", projection)
        pred = _projected_combined(row, "pred", projection)
        tp += len(gold & pred)
        fp += len(pred - gold)
        fn += len(gold - pred)
    metric = _f1(tp, fp, fn)
    return {
        "precision": metric["precision"],
        "recall": metric["recall"],
        "f1": metric["f1"],
        "tp": tp,
        "fp": fp,
        "fn": fn,
    }


def _projected_combined(row: dict[str, Any], source: str, projection: str) -> set[str]:
    if source == "gold":
        articles = normalize_articles(row.get("expected_followed_articles")) | normalize_articles(
            row.get("expected_violated_articles")
        )
    else:
        parsed = row.get("parsed") or {}
        articles = normalize_articles(parsed.get("followed_articles")) | normalize_articles(
            parsed.get("violated_articles")
        )
    if projection == "article":
        return {_article_key(article) for article in articles if _article_key(article)}
    if projection == "family":
        return {_article_family(article) for article in articles if _article_family(article)}
    raise ValueError(f"Unknown projection: {projection}")


def _family_metrics(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        gold = _projected_combined(row, "gold", "family")
        pred = _projected_combined(row, "pred", "family")
        for family in gold | pred:
            counts[family]["tp"] += int(family in gold and family in pred)
            counts[family]["fp"] += int(family not in gold and family in pred)
            counts[family]["fn"] += int(family in gold and family not in pred)
            counts[family]["support"] += int(family in gold)
    metrics = []
    for family in _ordered_families(counts):
        counter = counts[family]
        metric = _f1(counter["tp"], counter["fp"], counter["fn"])
        metrics.append(
            {
                "family": family,
                "support": counter["support"],
                "precision": metric["precision"],
                "recall": metric["recall"],
                "f1": metric["f1"],
                "tp": counter["tp"],
                "fp": counter["fp"],
                "fn": counter["fn"],
            }
        )
    return metrics


def _count_calibration(rows: list[dict[str, Any]]) -> dict[str, Any]:
    deltas: Counter[int] = Counter()
    exact = 0
    total_gold = total_pred = 0
    for row in rows:
        gold = _projected_combined(row, "gold", "article")
        pred = _projected_combined(row, "pred", "article")
        delta = len(pred) - len(gold)
        deltas[delta] += 1
        exact += int(delta == 0)
        total_gold += len(gold)
        total_pred += len(pred)
    total = len(rows)
    return {
        "examples": total,
        "exact_article_count_match": exact / total if total else 0.0,
        "mean_gold_article_count": total_gold / total if total else 0.0,
        "mean_pred_article_count": total_pred / total if total else 0.0,
        "mean_pred_minus_gold": (total_pred - total_gold) / total if total else 0.0,
        "delta_distribution": {str(k): v for k, v in sorted(deltas.items())},
    }


def _error_family_breakdown(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        gold = _projected_combined(row, "gold", "family")
        pred = _projected_combined(row, "pred", "family")
        for family in pred - gold:
            counts[family]["false_positive"] += 1
        for family in gold - pred:
            counts[family]["false_negative"] += 1
    return [
        {
            "family": family,
            "false_positive": counter["false_positive"],
            "false_negative": counter["false_negative"],
        }
        for family, counter in sorted(
            counts.items(),
            key=lambda item: (-(item[1]["false_positive"] + item[1]["false_negative"]), item[0]),
        )
    ]


def _per_article_metrics(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        gold = normalize_articles(row.get("expected_violated_articles"))
        parsed = row.get("parsed") or {}
        pred = normalize_articles(parsed.get("violated_articles"))
        for article in gold | pred:
            key = _article_key(article)
            if not key:
                continue
            counts[key]["tp"] += int(article in gold and article in pred)
            counts[key]["fp"] += int(article not in gold and article in pred)
            counts[key]["fn"] += int(article in gold and article not in pred)
            counts[key]["support"] += int(article in gold)
    metrics = []
    for article, counter in counts.items():
        metric = _f1(counter["tp"], counter["fp"], counter["fn"])
        metrics.append(
            {
                "article": article,
                "family": _article_family(article),
                "support": counter["support"],
                "precision": metric["precision"],
                "recall": metric["recall"],
                "f1": metric["f1"],
            }
        )
    metrics.sort(key=lambda row: (-row["support"], _article_sort_key(row["article"])))
    return metrics


def _f1(tp: int, fp: int, fn: int) -> dict[str, float]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


def _article_key(article: Any) -> str:
    match = re.search(r"(?:Article|Art\.?)[^0-9]*(\d+)", str(article), flags=re.IGNORECASE)
    return f"Article {match.group(1)}" if match else ""


def _article_family(article: Any) -> str:
    key = _article_key(article)
    match = re.search(r"(\d+)", key)
    if not match:
        return ""
    number = int(match.group(1))
    for family, articles in ARTICLE_FAMILIES.items():
        if number in articles:
            return family
    return "Other"


def _ordered_families(counts: dict[str, Counter[str]]) -> Iterable[str]:
    preferred = list(ARTICLE_FAMILIES) + ["Other"]
    yielded = set()
    for family in preferred:
        if family in counts:
            yielded.add(family)
            yield family
    for family in sorted(set(counts) - yielded):
        yield family


def _article_sort_key(article: str) -> tuple[int, str]:
    match = re.search(r"(\d+)", article)
    return (int(match.group(1)) if match else 10**9, article)


def _plot_family_f1(metrics: list[dict[str, Any]], path: Path) -> None:
    plt.rcParams.update(
        {
            "font.size": 14,
            "axes.titlesize": 17,
            "axes.labelsize": 15,
            "xtick.labelsize": 13,
            "ytick.labelsize": 13,
        }
    )
    rows = [row for row in metrics if row["support"] > 0]
    labels = [row["family"] for row in rows]
    f1s = [row["f1"] for row in rows]
    supports = [row["support"] for row in rows]

    fig, ax = plt.subplots(figsize=(9.5, 5.4))
    bars = ax.barh(labels, f1s, color="#3f6f8f")
    ax.set_xlim(0, 1)
    ax.set_xlabel("Family-level F1")
    ax.set_title("Skill Performance by GDPR Article Family")
    ax.invert_yaxis()
    for bar, support in zip(bars, supports):
        ax.text(
            min(bar.get_width() + 0.02, 0.98),
            bar.get_y() + bar.get_height() / 2,
            f"n={support}",
            va="center",
            fontsize=13,
        )
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _plot_count_calibration(calibration: dict[str, Any], path: Path) -> None:
    distribution = {int(k): v for k, v in calibration["delta_distribution"].items()}
    xs = list(range(min(distribution), max(distribution) + 1))
    ys = [distribution.get(x, 0) for x in xs]

    fig, ax = plt.subplots(figsize=(8, 4.4))
    colors = ["#bd6b73" if x > 0 else "#6d8f70" if x < 0 else "#3f6f8f" for x in xs]
    ax.bar(xs, ys, color=colors)
    ax.axvline(0, color="#222222", linewidth=1)
    ax.set_xlabel("Predicted article count - gold article count")
    ax.set_ylabel("Number of examples")
    ax.set_title("Article Count Calibration")
    ax.set_xticks(xs)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _plot_error_family(errors: list[dict[str, Any]], path: Path) -> None:
    rows = [row for row in errors if row["false_positive"] or row["false_negative"]]
    labels = [row["family"] for row in rows]
    fps = [row["false_positive"] for row in rows]
    fns = [row["false_negative"] for row in rows]

    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.barh(labels, fps, label="False positives", color="#bd6b73")
    ax.barh(labels, fns, left=fps, label="False negatives", color="#d6a85f")
    ax.set_xlabel("Number of family-level errors")
    ax.set_title("Skill Error Types by Article Family")
    ax.invert_yaxis()
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _render_markdown(report: dict[str, Any]) -> str:
    ablations = report["evaluation_ablations"]
    calibration = report["article_count_calibration"]
    lines = ["# GDPR Skill-Centric Ablations", ""]
    lines.append("## Evaluation Ablations")
    lines.append("")
    lines.append("| Evaluation | Precision | Recall | F1 |")
    lines.append("|---|---:|---:|---:|")
    strict = ablations["strict_article_and_stance"]
    lines.append(
        f"| Strict article + stance | -- | -- | {strict['combined_article_f1']:.4f} |"
    )
    article = ablations["article_id_only_ignore_stance"]
    lines.append(f"| Article ID only, ignore followed/violated stance | {article['precision']:.4f} | {article['recall']:.4f} | {article['f1']:.4f} |")
    family = ablations["article_family_ignore_stance"]
    lines.append(f"| Article family only, ignore stance | {family['precision']:.4f} | {family['recall']:.4f} | {family['f1']:.4f} |")

    lines.append("")
    lines.append("## Article Count Calibration")
    lines.append("")
    lines.append(f"- Exact article-count match: {calibration['exact_article_count_match']:.4f}")
    lines.append(f"- Mean gold article count: {calibration['mean_gold_article_count']:.2f}")
    lines.append(f"- Mean predicted article count: {calibration['mean_pred_article_count']:.2f}")
    lines.append(f"- Mean predicted minus gold count: {calibration['mean_pred_minus_gold']:.2f}")

    lines.append("")
    lines.append("## Family-Level Skill Performance")
    lines.append("")
    lines.append("| Family | Support | Precision | Recall | F1 |")
    lines.append("|---|---:|---:|---:|---:|")
    for row in report["family_metrics"]:
        if row["support"] == 0:
            continue
        lines.append(f"| {row['family']} | {row['support']} | {row['precision']:.4f} | {row['recall']:.4f} | {row['f1']:.4f} |")

    lines.append("")
    lines.append("## Top Violated Articles")
    lines.append("")
    lines.append("| Article | Family | Support | Precision | Recall | F1 |")
    lines.append("|---|---|---:|---:|---:|---:|")
    for row in report["per_article_violated_metrics"][:12]:
        lines.append(f"| {row['article']} | {row['family']} | {row['support']} | {row['precision']:.4f} | {row['recall']:.4f} | {row['f1']:.4f} |")

    lines.append("")
    lines.append("## Figures")
    lines.append("")
    for name, path in report["figures"].items():
        lines.append(f"- {name}: `{path}`")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
