# GDPR Article Classification and Rule Plan

## Goal

This document classifies the full GDPR article space for a rule-based case analysis system.

The purpose is not to claim that every article can be reduced to a simple logic rule.
Instead, the purpose is to separate:

- articles that should directly drive case-level decision rules
- articles that should support definitions, applicability, and interpretation
- articles that are primarily institutional, procedural, or remedial and should not be part of the first-pass decision engine

## Source Basis

This classification follows the official chapter structure of Regulation (EU) 2016/679 and is informed by:

- official GDPR text on EUR-Lex / EU Publications Office
- the chapter and article structure visible in GDPR reference sites mirroring the Regulation
- the benchmark-oriented case framing from PrivaCI-Bench

References:

- [Official GDPR publication metadata](https://op.europa.eu/en/publication-detail/-/publication/3e485e15-11bd-11e6-ba9a-01aa75ed71a1/)
- [EUR-Lex GDPR text](https://eur-lex.europa.eu/LexUriServ/LexUriServ.do?uri=CELEX%3A32016R0679%3Aen%3ANOT)
- [Luxembourg DPA chapter/article index](https://cnpd.public.lu/en/legislation/droit-europ/union-europeenne/rgpd.html)
- [PrivaCI-Bench paper](https://aclanthology.org/2025.acl-long.518/)

## Classification Principle

We classify GDPR articles into four implementation tiers.

### Tier A: Direct Decision Rules

These articles are good first-class rule targets for case-level compliance analysis.

Characteristics:

- frequently implicated in benchmark-style case descriptions
- strong fact-to-rule mapping
- suitable for direct violation or compliance checks

### Tier B: Secondary Decision Rules

These articles are still case-relevant, but they often need richer facts, more exceptions, or more interaction with other articles.

Characteristics:

- important for compliance analysis
- ruleable, but less stable in short case texts
- better implemented after Tier A

### Tier C: Applicability / Interpretation Support

These articles are important, but mainly as definitions, scope gates, interpretive context, or support logic.

Characteristics:

- not usually the final article cited as the main violation in short benchmark cases
- useful for gating or contextual checks

### Tier D: Institutional / Procedural / Remedial

These articles are generally not suitable as first-pass case-decision rules for this project.

Characteristics:

- supervisory authority structure
- cooperation mechanisms
- remedies, penalties, committee powers, delegated acts, final provisions
- often outside the information contained in a short case description

## Full-Article Classification

### Chapter I: General Provisions

#### Articles 1-4

- Article 1: Tier C
- Article 2: Tier C
- Article 3: Tier C
- Article 4: Tier C

Rule plan:

- use Articles 2 and 3 as applicability gates
- use Article 4 as the definition layer for terms such as personal data, processing, controller, processor, recipient, consent, profiling
- do not treat these as the main output articles in most benchmark cases

### Chapter II: Principles

#### Articles 5-11

- Article 5: Tier A
- Article 6: Tier A
- Article 7: Tier A
- Article 8: Tier B
- Article 9: Tier A
- Article 10: Tier B
- Article 11: Tier C

Rule plan:

- Article 5:
  use for principle violations such as unlawful, unfair, non-transparent, excessive, or purpose-mismatched processing
- Article 6:
  core lawful-basis rule
- Article 7:
  consent-validity rule
- Article 8:
  child-consent rule for information society services; add later due to fact requirements
- Article 9:
  special-category data rule
- Article 10:
  criminal-conviction data rule; important but less common and often context-sensitive
- Article 11:
  support rule for identification-dependent rights rather than a primary decision rule

### Chapter III: Rights of the Data Subject

#### Section 1: Transparency and modalities

- Article 12: Tier B
- Article 13: Tier B
- Article 14: Tier B

Rule plan:

- build notice/transparency rules
- trigger when the case explicitly mentions hidden collection, no notice, lack of disclosure, or failure to inform the data subject
- keep as Tier B because many cases do not provide enough information to resolve these duties confidently

#### Section 2: Information and access

- Article 15: Tier B

Rule plan:

- trigger when the case explicitly concerns access requests, copies of data, or refusal to provide access

#### Section 3: Rectification and erasure

- Article 16: Tier B
- Article 17: Tier B
- Article 18: Tier B
- Article 19: Tier D

Rule plan:

- Article 16:
  rectification requests and correction failures
- Article 17:
  erasure / deletion requests
- Article 18:
  restriction of processing requests
- Article 19:
  downstream notification of rectification/erasure/restriction decisions is too procedural for first-pass implementation

#### Section 4: Portability and objection

- Article 20: Tier B
- Article 21: Tier A
- Article 22: Tier B

Rule plan:

- Article 20:
  portability rights
- Article 21:
  objection rights, especially direct marketing; high-value Tier A rule
- Article 22:
  automated decision-making and significant effects; important, but needs careful factual gating

#### Section 5: Restrictions

- Article 23: Tier D

Rule plan:

- generally not suitable for first-pass case decisions in benchmark-style short cases

### Chapter IV: Controller and Processor

#### Section 1: General obligations

- Article 24: Tier B
- Article 25: Tier B
- Article 26: Tier B
- Article 27: Tier D
- Article 28: Tier A
- Article 29: Tier C
- Article 30: Tier B
- Article 31: Tier D

Rule plan:

- Article 24:
  accountability and implementation of measures
- Article 25:
  privacy by design / default
- Article 26:
  joint controllers
- Article 27:
  EU representative requirement; important but niche for short-case automation
- Article 28:
  processor contract / instruction rule; Tier A
- Article 29:
  processing under authority; support article
- Article 30:
  records of processing
- Article 31:
  cooperation with supervisory authorities; procedural

#### Section 2: Security and breach

- Article 32: Tier A
- Article 33: Tier A
- Article 34: Tier A

Rule plan:

- Article 32:
  inadequate security measures, encryption, resilience, access control
- Article 33:
  failure to notify supervisory authority after a reportable breach
- Article 34:
  failure to communicate a high-risk breach to data subjects

#### Section 3: Impact assessment and prior consultation

- Article 35: Tier A
- Article 36: Tier B

Rule plan:

- Article 35:
  missing DPIA for high-risk processing
- Article 36:
  prior consultation with supervisory authority; important but more procedural

#### Section 4: DPO

- Article 37: Tier B
- Article 38: Tier B
- Article 39: Tier B

Rule plan:

- only trigger when the case clearly concerns missing DPO appointment, DPO independence, or DPO tasks

#### Section 5: Codes and certification

- Article 40: Tier D
- Article 41: Tier D
- Article 42: Tier D
- Article 43: Tier D

Rule plan:

- generally out of scope for first-pass case reasoning

### Chapter V: Transfers of Personal Data to Third Countries or International Organisations

#### Articles 44-50

- Article 44: Tier B
- Article 45: Tier B
- Article 46: Tier B
- Article 47: Tier D
- Article 48: Tier B
- Article 49: Tier B
- Article 50: Tier D

Rule plan:

- build a transfer module later
- trigger when the case explicitly concerns international transfer, foreign government demands, or transfer safeguards
- keep these out of first implementation unless the benchmark slice strongly features them

### Chapter VI: Independent Supervisory Authorities

#### Articles 51-59

- Articles 51-59: Tier D

Rule plan:

- no first-pass implementation
- institutional and supervisory structure, not core case-level compliance mapping

### Chapter VII: Cooperation and Consistency

#### Articles 60-76

- Articles 60-76: Tier D

Rule plan:

- no first-pass implementation

### Chapter VIII: Remedies, Liability and Penalties

#### Articles 77-84

- Article 77: Tier D
- Article 78: Tier D
- Article 79: Tier D
- Article 80: Tier D
- Article 81: Tier D
- Article 82: Tier D
- Article 83: Tier D
- Article 84: Tier D

Rule plan:

- do not use as core case-classification rules in the first engine
- these matter for enforcement and remedies, not primarily for whether the described processing itself is lawful

### Chapter IX: Specific Processing Situations

#### Articles 85-91

- Article 85: Tier D
- Article 86: Tier D
- Article 87: Tier D
- Article 88: Tier B
- Article 89: Tier B
- Article 90: Tier D
- Article 91: Tier D

Rule plan:

- Article 88:
  employment-context processing may matter if the benchmark slice includes workplace cases
- Article 89:
  archiving, research, statistics; useful later if the cases require it
- others are too specialized or member-state-dependent for first-pass implementation

### Chapters X and XI: Delegated Acts and Final Provisions

#### Articles 92-99

- Articles 92-99: Tier D

Rule plan:

- no first-pass implementation

## Category-Level Rule Modules

The implementation should follow modules, not article-by-article ad hoc coding.

### Module 1: Applicability and Definitions

Articles:

- 2, 3, 4

Purpose:

- decide whether the case plausibly falls under GDPR
- define the roles and data categories needed by downstream rules

Example outputs:

- `gdpr_applicable`
- `personal_data_present`
- `special_category_data_present`
- `controller_present`
- `processor_present`

### Module 2: Core Lawfulness and Principles

Articles:

- 5, 6, 7, 9, 10

Purpose:

- determine whether the processing has a lawful basis
- determine whether sensitive data triggers extra restrictions
- determine whether principle-level violations are strongly suggested

Example rule outputs:

- `violates_article_6`
- `violates_article_7`
- `violates_article_9`
- `violates_article_5`

### Module 3: Data Subject Rights

Articles:

- 12-22

Purpose:

- determine whether the case concerns a rights request or objection
- determine whether the controller's response appears inadequate

Recommended implementation order:

1. Article 21
2. Article 15
3. Article 17
4. Article 22
5. others

### Module 4: Controller / Processor Governance

Articles:

- 24-30

Purpose:

- determine whether the controller/processor setup appears compliant

Recommended implementation order:

1. Article 28
2. Article 25
3. Article 24
4. Article 26
5. Article 30

### Module 5: Security and Breach

Articles:

- 32-35

Purpose:

- detect weak security, breaches, missing notification, and high-risk processing without DPIA

Recommended implementation order:

1. Article 32
2. Article 33
3. Article 34
4. Article 35
5. Article 36

### Module 6: International Transfers

Articles:

- 44-49

Purpose:

- determine whether international transfer safeguards are implicated

Implementation:

- defer until core engine is stable

### Module 7: Special Contexts

Articles:

- 88, 89

Purpose:

- employment and research contexts

Implementation:

- defer until benchmark evidence shows they matter

## Recommended Implementation Order

### Phase 1

Implement:

- Applicability and Definitions
- Core Lawfulness and Principles
- Article 21
- Article 28
- Articles 32-35

This covers the highest-signal GDPR case patterns for benchmark-style tasks.

### Phase 2

Implement:

- Articles 12-17
- Article 22
- Articles 24-26
- Article 30

### Phase 3

Implement:

- Articles 44-49
- Articles 88-89

### Phase 4

Only if needed:

- selected procedural or institutional hooks from Tier D for richer analysis or explanation

## What This Means for the Engine

The engine should not be described as:

- "full GDPR formalizer"

It should be described as:

- "a GDPR case-analysis engine with phased article coverage"

That wording is more accurate and scientifically safer.
