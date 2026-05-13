# GDPR Phase 2.1 Notes

## Goal

Phase 2.1 extends the data-subject rights module and improves evaluation fairness.

It adds:

- Article 15 access-right rules
- Article 17 erasure-right rules
- article citation normalization in the scorer

## New Extraction Signals

The fact schema now includes:

- `access_request_submitted`
- `access_request_unfulfilled_or_late`
- `erasure_request_submitted`
- `erasure_request_unfulfilled_or_late`
- `consent_absent`

The extractor prompt now explicitly asks for:

- access requests that were not adequately, completely, or timely fulfilled
- deletion or erasure requests that were not fulfilled or not answered in time
- explicit absence of consent for marketing or commercial offers

## New Rules

### Article 15

Triggers when:

- a data subject requests access to their personal data
- the controller does not adequately, completely, or timely fulfill the request

### Article 17

Triggers when:

- a data subject requests deletion or erasure
- the controller does not delete the data or does not respond in time

## Scoring Improvement

The scorer now normalizes article citations before comparison.

Examples:

- `Article 6 - Lawfulness of processing` -> `Article 6`
- `Article 6(1)` -> `Article 6(1)`
- `Article 5(1)(c) - Data Minimization` -> `Article 5(1)(c)`

This avoids undercounting correct predictions due to citation-label variants in the dataset.

Implementation:

- [privaci_eval/scoring.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/scoring.py)

## Targeted Evaluation

Targeted set:

- [data/gdpr_article_15_17_eval.jsonl](/Users/nanjunzhou/Documents/HKUST/IP/data/gdpr_article_15_17_eval.jsonl)

Latest run:

- [runs/gdpr_rule_article_15_17_phase21.jsonl](/Users/nanjunzhou/Documents/HKUST/IP/runs/gdpr_rule_article_15_17_phase21.jsonl)
- [runs/gdpr_rule_article_15_17_phase21.summary.json](/Users/nanjunzhou/Documents/HKUST/IP/runs/gdpr_rule_article_15_17_phase21.summary.json)

Result:

```text
Examples: 8
Label accuracy: 1.0000
Violated article precision: 0.7083
Violated article recall: 0.7727
Violated article F1: 0.7391
```

## Regression Check

Re-scoring the Phase 2 Article 12/13/14 run with article normalization gives:

```text
Examples: 8
Label accuracy: 1.0000
Violated article precision: 0.6923
Violated article recall: 0.8182
Violated article F1: 0.7500
```

Artifacts:

- [runs/gdpr_rule_article_12_13_14_phase2b.normalized.summary.json](/Users/nanjunzhou/Documents/HKUST/IP/runs/gdpr_rule_article_12_13_14_phase2b.normalized.summary.json)

## Interpretation

Phase 2.1 successfully adds access and erasure rights handling.

Remaining issues:

- Article 31, Article 26, and Article 27 still appear in targeted samples but are outside current implementation scope.
- Some complex scraping / biometric cases still over-trigger Article 9 or Article 14 depending on how the extractor interprets source and data-category signals.
- Positive `followed_articles` logic remains limited.

## Recommended Next Step

The next highest-value expansion is likely:

- Article 26 for joint controllers
- Article 27 for EU representative
- Article 31 for cooperation with supervisory authority

Alternatively, if we want a better benchmark number quickly, run a larger mixed targeted evaluation across the currently supported article set and tune the biggest false positives.
