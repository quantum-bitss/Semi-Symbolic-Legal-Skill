# GDPR Rule Engine Phase 2.4 Notes

## Goal

Phase 2.4 adds narrow rule coverage for the 15 GDPR main articles that appeared in the PrivaCI-Bench GDPR split but were not explicitly implemented after Phase 2.3.

Newly implemented articles:

```text
4, 10, 18, 19, 20, 23, 29, 36, 49, 58, 77, 82, 83, 85, 89
```

The rule engine now has explicit coverage for all 45 main articles observed in the local PrivaCI-Bench GDPR split.

## Rule Design

The new rules are intentionally narrow because many of these articles are definitions, remedies, regulator powers, special contexts, or follow-only benchmark labels.

- `Article 4`: invalid consent as a definition problem, especially opt-out, assumed, bundled, or non-specific consent.
- `Article 10`: criminal-offence / law-enforcement-context data without a clear authorization basis.
- `Article 18`: restriction-of-processing request not fulfilled.
- `Article 19`: recipients not notified after rectification, erasure, or restriction.
- `Article 20`: portability request fulfilled or refused.
- `Article 23`: lawful governmental / national-security restriction.
- `Article 29`: processor acts without controller instructions.
- `Article 36`: prior consultation required but missing after high-risk processing / DPIA.
- `Article 49`: transfer derogation present.
- `Article 58`: failure to comply with a supervisory-authority order.
- `Article 77`: data subject not informed about DPA complaint right.
- `Article 82`: cookie interface makes rejection materially harder than acceptance.
- `Article 83`: failure to comply with supervisory-authority orders supporting administrative penalties.
- `Article 85`: journalism / freedom-of-expression context.
- `Article 89`: research, archiving, or statistical processing with safeguards.

## Targeted Evaluation

Dataset:

- `data/gdpr_article_remaining15_eval.jsonl`

Prediction output:

- `runs/gdpr_rule_remaining15_v1_22.jsonl`
- `runs/gdpr_rule_remaining15_v1_22.summary.json`

Results:

```text
Examples: 22
Label accuracy: 0.9091
Invalid labels: 0
Article F1 (combined): P=0.3548 R=0.4583 F1=0.4000
Violated article F1: P=0.3793 R=0.4583 F1=0.4151
Followed article F1: P=0.0000 R=0.0000 F1=0.0000
```

This targeted set is noisy and incomplete for follow-only articles because the current subset builder primarily selects positive `violated_articles`. Several of the newly covered articles, such as `Article 20`, `Article 23`, `Article 49`, `Article 85`, and `Article 89`, appear in PrivaCI-Bench mostly or only as followed labels.

## Current Coverage

Articles explicitly covered after Phase 2.4:

```text
4, 5, 6, 7, 8, 9, 10,
12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23,
24, 25, 26, 27, 28, 29, 30, 31,
32, 33, 34, 35, 36, 37, 38, 39,
44, 45, 46, 49,
58,
77, 82, 83,
85, 89
```

That is all 45 main article numbers observed in the local PrivaCI-Bench GDPR split.

## Caveats

- This is implementation coverage, not full-dataset benchmark validation.
- Full GDPR split evaluation has still not been run in this phase.
- The remaining-15 rules are useful for avoiding blind spots, but they should be interpreted as narrow benchmark-oriented hooks rather than complete legal reasoning for those articles.
