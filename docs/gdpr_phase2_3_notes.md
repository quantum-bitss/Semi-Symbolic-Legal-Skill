# GDPR Rule Engine Phase 2.3 Notes

## Goal

Phase 2.3 expands the static GDPR skill from the previous 18-article core to the next high-value PrivaCI-Bench articles.

New target articles:

- `Article 8`: children's consent in online / information-society contexts
- `Article 16`: rectification
- `Article 22`: automated individual decision-making
- `Article 24`: controller accountability
- `Article 25`: data protection by design and by default
- `Article 30`: records of processing activities
- `Article 37`: DPO designation and contact availability
- `Article 38`: DPO position, independence, involvement, and reporting line
- `Article 39`: DPO tasks
- `Article 44`: general transfer principle
- `Article 45`: adequacy-decision transfer basis
- `Article 46`: transfer safeguards

The engine now has explicit rules for 30 main GDPR articles:

```text
5, 6, 7, 8, 9,
12, 13, 14, 15, 16, 17, 21, 22,
24, 25, 26, 27, 28, 30, 31,
32, 33, 34, 35,
37, 38, 39,
44, 45, 46
```

## Fact Schema Additions

Phase 2.3 adds fact fields for:

- child data subjects and missing guardian consent
- rectification requests
- significant automated decisions and missing explanation/safeguards
- controller accountability and privacy-by-design/default failures
- missing or incomplete processing records
- DPO appointment, independence, involvement, reporting, contact, and task-performance issues
- international transfers, adequacy decisions, safeguards, and challenged or ineffective safeguards

The transfer module includes `transfer_safeguards_challenged_or_ineffective` because PrivaCI-Bench has cases where SCCs are present but the transfer is still labelled unlawful due to Schrems II / NOYB / no equivalent protection concerns.

## Rule Plan

The rules remain semi-symbolic:

- LLM extractor maps the case into structured facts.
- Deterministic rules map facts into GDPR article hits.

Examples:

- `Article 8`: child data subject + online publication/information-society context + missing guardian consent.
- `Article 16`: rectification request + missing or late fulfillment.
- `Article 22`: automated decision + significant effect + missing explanation/safeguard.
- `Article 24`: explicit missing accountability or compliance-demonstration measures.
- `Article 25`: explicit privacy-by-design/default failure.
- `Article 30`: missing or incomplete processing records.
- `Article 37`: required DPO missing, or DPO contact details missing.
- `Article 38`: DPO not involved, conflict of interest, or no direct report to top management.
- `Article 39`: DPO monitoring/advisory tasks not performed.
- `Article 44/46`: international transfer with missing or challenged safeguards.
- `Article 45/46` follow hits: only when adequacy or transfer safeguards are explicitly positive.

## Evaluation

Dataset:

- `data/gdpr_article_phase23_eval.jsonl`

Final output:

- `runs/gdpr_rule_phase23_v3_26.jsonl`
- `runs/gdpr_rule_phase23_v3_26.summary.json`

Results:

```text
Examples: 26
Label accuracy: 0.9615
Invalid labels: 0
Article F1 (combined): P=0.5591 R=0.7761 F1=0.6500
Violated article F1: P=0.5714 R=0.7761 F1=0.6582
Followed article F1: P=0.0000 R=0.0000 F1=0.0000
```

Transfer-specific retest after adding `transfer_safeguards_challenged_or_ineffective`:

```text
Examples: 4
Label accuracy: 1.0000
Violated article F1: P=0.5625 R=0.9000 F1=0.6923
```

The main remaining label error is a low-information broad-label sample whose gold label lists many articles but whose case text only says that unspecified processing details raised GDPR concerns.

## Remaining Issues

- `Article 24` is still over-triggered when the extractor interprets many violations as accountability failures.
- `Article 25` can over-trigger in security/design overlap cases.
- Positive `followed_articles` remain weak; the current engine is still primarily optimized for violated-article recall.
- Articles 18, 19, 20, 23, 29, 36, 58, 77, 82, 83, 85, and 89 remain outside explicit rule coverage.

## Precision Tuning

After the first Phase 2.3 pass, `Article 24` and `Article 25` were the largest precision issues. The rule engine now narrows them:

- `Article 24` requires an explicit accountability/compliance-measure failure plus a rights, transparency, or information-response problem. It no longer fires merely because any GDPR violation exists.
- `Article 25` requires a design/default failure tied to marketing, third-party marketing sharing, purpose mismatch, or unauthorized use, and avoids pure security-incident cases.

Precision-tuned output:

- `runs/gdpr_rule_phase23_precision_v1_26.jsonl`
- `runs/gdpr_rule_phase23_precision_v1_26.summary.json`

Precision-tuned results:

```text
Examples: 26
Label accuracy: 0.9615
Invalid labels: 0
Article F1 (combined): P=0.5833 R=0.7313 F1=0.6490
Violated article F1: P=0.6049 R=0.7313 F1=0.6622
```

Compared with the pre-tuning Phase 2.3 result:

```text
Violated article precision: 0.5714 -> 0.6049
Violated article recall:    0.7761 -> 0.7313
Violated article F1:        0.6582 -> 0.6622
```

This is a conservative precision tradeoff: fewer false-positive governance/design articles, with a modest recall decrease.
