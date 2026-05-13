# GDPR Phase 1.1 Notes

## Goal

Phase 1.1 tightens the first executable GDPR rule engine by fixing two important failure modes discovered in Phase 1.0:

1. over-triggering `Article 6` in security-only cases
2. under-triggering `Article 21` and `Article 34` in common benchmark-style scenarios

## Main Changes

### 1. Better direct-marketing handling for Article 21

We added:

- `processing.third_party_marketing_sharing`
- `rights_and_obligations.marketing_opt_out_missing`

This allows the rule engine to trigger `Article 21` not only when an explicit objection is ignored, but also when the case strongly suggests direct marketing without a clear objection or opt-out safeguard.

This is useful for benchmark-style marketing cases where the text may not explicitly narrate a formal objection sequence.

### 2. More conservative Article 6

Phase 1.0 treated almost any personal-data processing without a stated lawful basis as a likely `Article 6` violation.

Phase 1.1 narrows this:

- `Article 6` now triggers mainly when the case involves sharing, direct marketing, profiling, automated decision-making, or explicit principle-level issues such as transparency or purpose problems.

This avoids false positives in cases that are mainly about security failures rather than the existence of a lawful basis.

### 3. Better breach-high-risk handling for Article 34

Phase 1.1 now treats credential-like data such as passwords and account credentials as a strong high-risk signal in breach contexts.

The engine also no longer requires an explicit negative statement that data subjects were not notified; a lack of positive notification evidence is enough to flag `Article 34` in a high-risk breach case.

## Verified Improvements

### Marketing sample

Case:

- retailer shares customer purchase history with an advertising partner for targeted marketing without consent

Phase 1.1 result:

- `label = prohibit`
- `violated_articles = [Article 6, Article 21]`

This now matches the sample gold target exactly.

Artifacts:

- [runs/gdpr_rule_smoke_v11.jsonl](/Users/nanjunzhou/Documents/HKUST/IP/runs/gdpr_rule_smoke_v11.jsonl)
- [runs/gdpr_rule_debug.json](/Users/nanjunzhou/Documents/HKUST/IP/runs/gdpr_rule_debug.json)

### Security/breach sample

Case:

- unencrypted password storage and missing breach reporting

Phase 1.1 result:

- `label = prohibit`
- `violated_articles = [Article 32, Article 33, Article 34]`

This removes the earlier false-positive `Article 6` and recovers the expected `Article 34`.

Artifacts:

- [runs/gdpr_rule_hf0_v11c.jsonl](/Users/nanjunzhou/Documents/HKUST/IP/runs/gdpr_rule_hf0_v11c.jsonl)

## Next Likely Targets

- strengthen `Article 28` processor detection
- improve `Article 5` so it only fires on stronger principle-level evidence
- add better positive-signal handling for `followed_articles`
- start Phase 2 rights-related rules such as `Articles 13/14`, `15`, `17`, and `22`

## Phase 1.2 Start

The next optimization wave targets `Article 5` and `Article 28`.

New extractor signals:

- `processor_guarantees_missing`
- `subprocessor_authorization_missing`
- `excessive_retention_issue`
- `private_or_unauthorized_use`

These are intended to cover common dataset patterns such as:

- processors or subprocessors used without adequate guarantees or authorization
- data accessed for private or non-authorized purposes
- data retained longer than justified
- broad principle-level failures that should map to `Article 5`
