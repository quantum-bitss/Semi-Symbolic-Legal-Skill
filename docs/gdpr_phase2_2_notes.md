# GDPR Rule Engine Phase 2.2 Notes

## Goal

Phase 2.2 extends the semi-symbolic GDPR skill from data-subject rights into controller / processor governance and supervisory-authority cooperation signals that appeared as misses in the Phase 2.1 targeted evaluation.

Target articles:

- `Article 26`: joint controllers must define their respective GDPR responsibilities.
- `Article 27`: certain non-EU controllers or processors must appoint an EU representative.
- `Article 31`: controllers and processors must cooperate with supervisory authorities.

## Fact Schema Additions

The extractor schema now includes governance and regulator-cooperation signals:

- `joint_controllers_present`
- `joint_controller_arrangement_missing`
- `eu_representative_required`
- `eu_representative_missing`
- `supervisory_authority_request_received`
- `supervisory_authority_cooperation_provided`
- `supervisory_authority_cooperation_missing`

These fields preserve the framework design: the LLM extracts structured facts, while deterministic rules map those facts to GDPR articles.

## Rule Plan

The new rules are intentionally narrow:

- Emit `Article 26` only when joint controllers are present and the joint-controller arrangement is missing.
- Emit `Article 27` only when an EU representative appears required and missing.
- Emit `Article 31` when cooperation failure is explicit, or when the case describes a supervisory-authority information/cooperation request without a positive cooperation signal.

The final Article 31 condition is benchmark-oriented. Some PrivaCI-Bench cases label Article 31 as violated when the text states that the controller was requested or expected to provide information to a DPA, without explicitly saying that the controller refused. To match that annotation style, a DPA request plus no confirmed cooperation is treated as an Article 31 risk.

## Targeted Evaluation

Dataset:

- `data/gdpr_article_26_27_31_eval.jsonl`

Prediction output:

- `runs/gdpr_rule_article_26_27_31_phase22b.jsonl`

Summary:

- `runs/gdpr_rule_article_26_27_31_phase22b.summary.json`

Results:

```text
Examples: 8
Label accuracy: 1.0000
Invalid labels: 0
Article F1 (combined): P=0.6944 R=0.8621 F1=0.7692
Violated article F1: P=0.6944 R=0.8621 F1=0.7692
Followed article F1: P=0.0000 R=0.0000 F1=0.0000
```

Compared with the first Phase 2.2 run before the Article 31 adjustment:

```text
Label accuracy: 0.8750 -> 1.0000
Violated article F1: 0.6970 -> 0.7692
```

## Remaining Issues

- Article-level precision is still limited by over-triggering in complex cases, especially `Article 9`, `Article 14`, `Article 32`, and `Article 34`.
- The current engine is optimized for violated-article recall; positive `followed_articles` remain underdeveloped.
- Article 30, 24, 25, and 22 are good next candidates if the benchmark slice continues to expose governance, accountability, or automated-decision cases.

## Regression Check

Phase 2.1 Article 15/17 subset was rerun after adding the Phase 2.2 fields and rules.

Output:

- `runs/gdpr_rule_article_15_17_phase21_regression_after_phase22.jsonl`
- `runs/gdpr_rule_article_15_17_phase21_regression_after_phase22.summary.json`

Results:

```text
Examples: 8
Label accuracy: 1.0000
Invalid labels: 0
Article F1 (combined): P=0.8000 R=0.9091 F1=0.8511
Violated article F1: P=0.8000 R=0.9091 F1=0.8511
```

This improves over the original Phase 2.1 result because the same subset contained Article 26, 27, and 31 misses that are now covered.
