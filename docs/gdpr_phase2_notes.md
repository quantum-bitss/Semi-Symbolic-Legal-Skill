# GDPR Phase 2 Notes

## Goal

Phase 2 adds a transparency and information-duty module for:

- Article 12
- Article 13
- Article 14

This addresses a Phase 1.2 failure mode where privacy-notice and information-duty cases were sometimes predicted as `permit` because the engine did not yet have dedicated rules for these articles.

## New Extraction Signals

The fact schema now includes:

- `privacy_notice_inaccessible`
- `processing_information_insufficient`
- `indirect_collection_without_notice`
- `data_origin_request_unanswered`
- `rights_request_submitted`
- `rights_request_response_late_or_missing`

The extraction prompt now asks the model to capture:

- broken or inaccessible privacy notices
- insufficient information about processing
- indirect or third-party data collection without informing the data subject
- unanswered information-origin requests
- late or missing responses to access, erasure, or information requests

## New Rule Logic

### Article 12

Triggers when the case suggests that information or rights communication was not clear, accessible, or timely.

Examples:

- privacy policy link is broken or redirects incorrectly
- data subject request is not answered in time
- request for data-origin information is not properly answered

### Article 13

Triggers when data subjects are not given required information about processing.

Examples:

- insufficient privacy notice
- missing information about how personal data is used
- inaccessible privacy-policy content during collection

### Article 14

Triggers when data appears to be obtained indirectly or from third-party lists without adequate notice or source information.

Examples:

- acquired marketing lists without informing data subjects
- data subject asks where data came from and receives no proper answer

## Additional Phase 2 Adjustment

The engine now has `consent_absent` so that marketing or commercial-offer cases can trigger Article 7 even when the text says consent is absent rather than framing it as invalid consent.

The Article 6 gate was also adjusted so pure information-duty cases are less likely to receive a spurious lawful-basis violation.

## Targeted Evaluation

Targeted set:

- [data/gdpr_article_12_13_14_eval.jsonl](/Users/nanjunzhou/Documents/HKUST/IP/data/gdpr_article_12_13_14_eval.jsonl)

Latest run:

- [runs/gdpr_rule_article_12_13_14_phase2b.jsonl](/Users/nanjunzhou/Documents/HKUST/IP/runs/gdpr_rule_article_12_13_14_phase2b.jsonl)
- [runs/gdpr_rule_article_12_13_14_phase2b.summary.json](/Users/nanjunzhou/Documents/HKUST/IP/runs/gdpr_rule_article_12_13_14_phase2b.summary.json)

Result:

```text
Examples: 8
Label accuracy: 1.0000
Violated article precision: 0.6538
Violated article recall: 0.7727
Violated article F1: 0.7083
```

## Interpretation

The new module successfully recovers Article 12/13/14 behavior on the targeted transparency cases.

Remaining issues:

- The current scorer uses exact string matching, so `Article 6` and `Article 6 - Lawfulness of processing` are treated as different articles.
- Article 15 and Article 17 are still missing, so rights-request cases can only partially match via Article 12.
- Some information-duty cases still attract Article 6 depending on how the extractor frames the underlying processing.

## Recommended Next Step

Phase 2.1 should add:

- Article 15 access-right rules
- Article 17 erasure-right rules
- citation normalization in the scorer so article variants such as `Article 6(1)` and `Article 6 - Lawfulness of processing` can be compared more fairly
