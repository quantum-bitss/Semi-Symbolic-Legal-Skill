from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from privaci_eval.schema import CaseExample


STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "have",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "that",
    "the",
    "their",
    "this",
    "to",
    "under",
    "was",
    "with",
}


@dataclass(frozen=True)
class RetrievalHit:
    ref_id: str
    article: str
    title: str
    summary: str
    score: float


def retrieve_context(
    case: CaseExample,
    db_path: str,
    top_k: int = 3,
) -> list[RetrievalHit]:
    path = Path(db_path)
    if not path.exists():
        raise FileNotFoundError(f"Retrieval database not found: {path}")

    query_tokens = _tokenize(f"{case.domain} {case.case_content}")
    hits: list[RetrievalHit] = []
    for record in _load_jsonl(path):
        score = _score_record(query_tokens, record)
        if score <= 0:
            continue
        hits.append(
            RetrievalHit(
                ref_id=str(record["id"]),
                article=str(record["article"]),
                title=str(record["title"]),
                summary=str(record["summary"]),
                score=score,
            )
        )

    hits.sort(key=lambda item: (-item.score, item.article, item.ref_id))
    return hits[:top_k]


def format_retrieval_context(hits: list[RetrievalHit]) -> str:
    if not hits:
        return ""
    lines = [
        "Retrieved legal references:",
        "Use these references as supporting context. They are summaries, not a substitute for the case facts.",
    ]
    for hit in hits:
        lines.append(
            f"- {hit.article} ({hit.title}): {hit.summary}"
        )
    return "\n".join(lines)


def _load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _score_record(query_tokens: set[str], record: dict) -> float:
    article_tokens = _tokenize(
        " ".join(
            [
                str(record.get("article", "")),
                str(record.get("title", "")),
                str(record.get("summary", "")),
                " ".join(str(item) for item in record.get("keywords", [])),
            ]
        )
    )
    overlap = query_tokens & article_tokens
    keyword_hits = query_tokens & {str(item).lower() for item in record.get("keywords", [])}
    score = float(len(overlap)) + 1.5 * float(len(keyword_hits))
    if str(record.get("article", "")).lower() in " ".join(query_tokens):
        score += 3.0
    return score


def _tokenize(text: str) -> set[str]:
    tokens = set()
    for raw in re.findall(r"[a-zA-Z0-9_]+", text.lower()):
        if raw in STOPWORDS:
            continue
        tokens.add(raw)
    return tokens
