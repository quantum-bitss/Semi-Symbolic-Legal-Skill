from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from privaci_eval.schema import CaseExample


def _load_hf_dataset(dataset_name_or_path: str, domain: str):
    try:
        from datasets import load_dataset, load_from_disk
    except ImportError as exc:
        raise RuntimeError(
            "The 'datasets' package is required. Install it with 'python3 -m pip install datasets'."
        ) from exc

    path = Path(dataset_name_or_path)
    if path.exists():
        dataset_dict = load_from_disk(str(path))
    else:
        dataset_dict = load_dataset(dataset_name_or_path)

    if domain not in dataset_dict:
        available = ", ".join(dataset_dict.keys())
        raise ValueError(
            f"Domain '{domain}' not found in dataset. Available splits: {available}"
        )
    return dataset_dict[domain]


def _normalize_text_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def load_cases(
    dataset_name_or_path: str,
    domain: str,
    offset: int = 0,
    limit: int = 10,
) -> list[CaseExample]:
    dataset_path = Path(dataset_name_or_path)
    if dataset_path.exists() and dataset_path.suffix.lower() == ".jsonl":
        return _load_cases_from_jsonl(dataset_path, domain, offset=offset, limit=limit)

    split = _load_hf_dataset(dataset_name_or_path, domain)
    end = min(len(split), offset + limit)
    rows = []
    for index in range(offset, end):
        record = split[index]
        rows.append(_record_to_case_example(record=record, domain=domain, index=index))
    return rows


def _record_to_case_example(record: dict[str, Any], domain: str, index: int) -> CaseExample:
    resolved_domain = str(record.get("domain", domain))
    return CaseExample(
        example_id=str(record.get("example_id", f"{resolved_domain}-{index}")),
        domain=resolved_domain,
        case_content=str(record.get("case_content", "")),
        norm_type=str(record.get("norm_type", "")),
        sender=_normalize_text_list(record.get("sender")),
        sender_role=_normalize_text_list(record.get("sender_role")),
        recipient=_normalize_text_list(record.get("recipient")),
        recipient_role=_normalize_text_list(record.get("recipient_role")),
        subject=_normalize_text_list(record.get("subject")),
        subject_role=_normalize_text_list(record.get("subject_role")),
        information_type=_normalize_text_list(record.get("information_type")),
        consent_form=str(record.get("consent_form", "")),
        purpose=str(record.get("purpose", "")),
        followed_articles=_normalize_text_list(record.get("followed_articles")),
        violated_articles=_normalize_text_list(record.get("violated_articles")),
        gold_label=str(record.get("norm_type", "")),
    )


def _load_cases_from_jsonl(
    path: Path,
    domain: str,
    offset: int,
    limit: int,
) -> list[CaseExample]:
    rows = []
    matched_records = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            record_domain = str(record.get("domain", domain))
            if record_domain != domain:
                continue
            matched_records.append(record)

    end = min(len(matched_records), offset + limit)
    for index in range(offset, end):
        rows.append(
            _record_to_case_example(
                record=matched_records[index],
                domain=domain,
                index=index,
            )
        )
    return rows
