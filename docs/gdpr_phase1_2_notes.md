# GDPR Phase 1.2 Notes

## Goal

Phase 1.2 focuses on `Article 5` and `Article 28`, using a targeted evaluation subset rather than only ad hoc examples.

## New Targeted Evaluation Set

Builder:

- [experiments/build_gdpr_article_subset.py](/Users/nanjunzhou/Documents/HKUST/IP/experiments/build_gdpr_article_subset.py)

Generated set:

- [data/gdpr_article_5_28_eval.jsonl](/Users/nanjunzhou/Documents/HKUST/IP/data/gdpr_article_5_28_eval.jsonl)

The subset contains:

- `Article 5` positive cases
- `Article 28` positive cases
- nearby negative cases that should not necessarily trigger `Article 5` or `Article 28`

## Rule Changes

### Article 5

The engine now separates broad `Article 5` principle issues from more specific sub-article signals:

- `Article 5(1)(a)` for lawfulness, fairness, or transparency principle issues
- `Article 5(1)(b)` for purpose limitation or unauthorized-purpose issues
- `Article 5(1)(c)` for data minimisation issues
- `Article 5(1)(e)` for excessive retention issues

To reduce false positives, transparency-only facts no longer automatically trigger `Article 5`. They must appear with stronger principle-level signals such as profiling, high-risk processing, automated decision-making, purpose mismatch, minimisation issues, or unauthorized use.

### Article 28

The extractor and rules now include:

- `processor_guarantees_missing`
- `subprocessor_authorization_missing`

This helps capture cases involving inadequate processor guarantees or unauthorized subprocessing.

### Article 6

The lawful-basis rule is now gated away from pure processor-governance cases. This reduces false `Article 6` hits when the primary issue is `Article 28`.

### Article 34

`Article 34` now requires a security incident before firing. This avoids false positives in high-risk biometric or sensitive-data cases that are not breach cases.

## Targeted Evaluation Result

Latest run:

- [runs/gdpr_rule_article_5_28_v12c.jsonl](/Users/nanjunzhou/Documents/HKUST/IP/runs/gdpr_rule_article_5_28_v12c.jsonl)
- [runs/gdpr_rule_article_5_28_v12c.summary.json](/Users/nanjunzhou/Documents/HKUST/IP/runs/gdpr_rule_article_5_28_v12c.summary.json)

Result:

```text
Examples: 6
Label accuracy: 0.8333
Violated article precision: 0.8333
Violated article recall: 0.4545
Violated article F1: 0.5882
```

Compared with the previous targeted run:

```text
Previous violated article F1: 0.4737
Current violated article F1: 0.5882
```

## Interpretation

The update improved precision and overall article F1 on the targeted set.

The remaining label error is a `Article 12 / Article 13` transparency-information case. Since those articles are not implemented yet, the current engine has no dedicated rule path for this case and predicts `permit`.

This is a useful signal: the next highest-value expansion is not more `Article 5` tuning, but Phase 2 support for `Article 12` and `Article 13`.

## Recommended Next Step

Implement a Phase 2 transparency and data-subject information module:

- `Article 12`
- `Article 13`
- `Article 14`

This should reduce the current false-negative behavior on privacy-notice and information-duty cases.
