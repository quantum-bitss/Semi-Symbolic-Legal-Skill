# PrivaCI Legal Skill Benchmark Framework

## Overview

This project is a lightweight benchmarking harness for evaluating different agent scaffoldings on PrivaCI-style legal compliance tasks.

It is designed for:

- comparing agents such as Codex, Claude Code, and OpenClaw
- comparing different skill prompts or skill-generation pipelines
- benchmarking structured legal compliance judgments on PrivaCI-Bench style cases

This framework is **inspired by and partially aligned with PrivaCI-Bench**, but it is **not yet a full reproduction of the paper's complete evaluation pipeline**.

Primary references:

- PrivaCI-Bench paper: [Reasoning over Contextual Integrity: Leveraging the Theory of Privacy Expectations for LLM-Driven Privacy Decision Making](https://aclanthology.org/2025.acl-long.518/)
- Paper PDF: [ACL Anthology PDF](https://aclanthology.org/2025.acl-long.518.pdf)
- Dataset card: [teapotlid/PrivaCI-Bench_cases](https://huggingface.co/datasets/teapotlid/PrivaCI-Bench_cases)
- Repository: [HKUST-KnowComp/PrivaCI-Bench](https://github.com/HKUST-KnowComp/PrivaCI-Bench)

## What Is Directly Based on PrivaCI-Bench

The following parts of this framework are directly motivated by the paper and dataset:

- The task formulation as a **legal/privacy compliance classification** problem over natural-language case descriptions.
- The legal domains used by the dataset, including GDPR, HIPAA, EU AI Act, and ACLU-related norms.
- The case-level fields exposed in the dataset, such as `sender`, `recipient`, `subject`, `information_type`, `consent_form`, `purpose`, `followed_articles`, `violated_articles`, and `case_content`.
- The main output label space, operationalized here as `permit`, `prohibit`, and `not_related`.
- The idea that legal/privacy decisions should be grounded in Contextual Integrity style information-flow structure plus article-level legal justification.

These align most closely with the paper's main compliance decision task and the released `PrivaCI-Bench_cases` dataset.

## What Is Our Engineering Extension

The following parts are project-specific engineering choices added for agent benchmarking:

- a unified `CaseExample` schema for local loading and normalization
- a wrapper-based adapter layer so different agent runtimes can be evaluated under one harness
- a dynamic `skill hook` interface for injecting skill text or retrieval context before each run
- JSONL prediction logging with prompt, parsed answer, and metadata
- a practical scorer focused on label correctness and article overlap

These are not claimed to be the official paper implementation. They are meant to support controlled comparison across agent scaffoldings.

## Task Definition

### Task

Given a legal/privacy scenario and a target legal domain, the agent should:

1. interpret the scenario as a contextual information-flow case
2. judge whether the conduct is permitted, prohibited, or not related to the target norm
3. identify relevant supporting or violated legal articles
4. optionally extract core Contextual Integrity elements such as sender, recipient, subject, information type, consent, and purpose

### Relation to the Paper

This task definition is based on the paper's legal compliance setting. In particular:

- the input is a natural-language case description
- the target is a normative judgment under a specific legal regime
- the reasoning is expected to track structured information-flow factors, which is central to the paper's Contextual Integrity framing

## Input Data Structure

### Canonical Internal Schema

Internally, each example is normalized into the `CaseExample` dataclass in [privaci_eval/schema.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/schema.py).

The full internal schema is:

```json
{
  "example_id": "GDPR-0",
  "domain": "GDPR",
  "case_content": "A retailer shares a customer's purchase history with an advertising partner for targeted marketing without obtaining consent.",
  "norm_type": "prohibit",
  "sender": ["Retailer"],
  "sender_role": ["Controller"],
  "recipient": ["Advertising Partner"],
  "recipient_role": ["Third Party"],
  "subject": ["Customer"],
  "subject_role": ["Data Subject"],
  "information_type": ["Purchase History"],
  "consent_form": "None",
  "purpose": "Targeted Marketing",
  "followed_articles": [],
  "violated_articles": ["Article 6", "Article 21"],
  "gold_label": "prohibit"
}
```

### Which Fields Come from PrivaCI-Bench

The following fields are directly derived from the released dataset structure:

- `norm_type`
- `sender`
- `sender_role`
- `recipient`
- `recipient_role`
- `subject`
- `subject_role`
- `information_type`
- `consent_form`
- `purpose`
- `followed_articles`
- `violated_articles`
- `case_content`

These correspond to the case-annotation style described in the paper and exposed in the `PrivaCI-Bench_cases` dataset.

### Which Fields Are Framework-Specific

The following fields are added by this framework:

- `example_id`
  This is a harness-level identifier such as `GDPR-0`.
- `domain`
  This is the selected dataset split or domain label used by the runner.
- `gold_label`
  This is a convenience alias currently populated from `norm_type` for scoring.

### Minimal Agent-Facing Input

Although the internal schema stores many fields, the current harness sends a minimal task payload to the agent:

```json
{
  "domain": "GDPR",
  "case_id": "GDPR-0",
  "case_content": "A retailer shares a customer's purchase history with an advertising partner for targeted marketing without obtaining consent."
}
```

This is a deliberate benchmark design choice. It makes the agent solve the task primarily from the scenario text and the injected skill, rather than from gold structured annotations.

### Input Data Sources

Supported sources:

- Hugging Face dataset name, for example `teapotlid/PrivaCI-Bench_cases`
- local dataset directory loadable by `datasets.load_from_disk`
- local `.jsonl` file for custom smoke tests

Implementation:

- loader: [privaci_eval/dataset.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/dataset.py)

## Skill Injection Interface

### Static Skill

The simplest mode is a fixed skill file:

- example: [skills/legal_privacy_skill.md](/Users/nanjunzhou/Documents/HKUST/IP/skills/legal_privacy_skill.md)

This file is inserted directly into the final prompt.

### Dynamic Skill Hook

To support future legal skill development, the framework includes a dynamic skill interface:

- runtime: [privaci_eval/skill_runtime.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/skill_runtime.py)
- example hook: [examples/skill_hook_echo.py](/Users/nanjunzhou/Documents/HKUST/IP/examples/skill_hook_echo.py)

The hook receives a JSON object containing:

```json
{
  "skill": {
    "name": "legal_privacy_skill",
    "source_path": "...",
    "instructions": "...",
    "metadata": {}
  },
  "case": {
    "example_id": "GDPR-0",
    "domain": "GDPR",
    "case_content": "...",
    "gold_label": "prohibit",
    "followed_articles": [],
    "violated_articles": ["Article 6", "Article 21"]
  }
}
```

The hook must return:

```json
{
  "rendered_instructions": "final skill text to inject into the prompt",
  "metadata": {
    "optional": "free-form metadata"
  }
}
```

### Why This Matters

This interface is intended to support future variants such as:

- domain-specific legal skill rendering
- legal article retrieval
- few-shot case retrieval
- agent-specific scaffolding
- ablation studies over different injected context

This is our extension and is not part of the original paper release.

## Prompt Construction

The final agent prompt is built in [privaci_eval/prompting.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/prompting.py).

Conceptually, the final prompt contains:

1. rendered skill instructions
2. target legal domain
3. the minimal case payload

This means the benchmark currently evaluates the combined effect of:

- the agent runtime
- the wrapper behavior
- the chosen skill or hook

## Output Data Structure

### Expected Agent Output

Each agent is expected to return JSON with the following shape:

```json
{
  "label": "permit | prohibit | not_related",
  "reasoning": "short explanation",
  "followed_articles": ["..."],
  "violated_articles": ["..."],
  "ci_elements": {
    "sender": ["..."],
    "recipient": ["..."],
    "subject": ["..."],
    "information_type": ["..."],
    "consent_form": "...",
    "purpose": "..."
  }
}
```

The schema is enforced at the wrapper level for Codex through:

- [wrappers/prediction_schema.json](/Users/nanjunzhou/Documents/HKUST/IP/wrappers/prediction_schema.json)

The wrapper utilities also normalize outputs and recover JSON where possible:

- [wrappers/common.py](/Users/nanjunzhou/Documents/HKUST/IP/wrappers/common.py)

### Relation to the Paper

The following output components are aligned with PrivaCI-Bench:

- the compliance label
- article-level legal grounding
- CI-related structured attributes

However, the exact JSON shape above is our framework format for standardizing agent outputs across runtimes.

### Logged Prediction Record

Each run is stored as a JSONL row containing both gold data and model output. A typical record looks like:

```json
{
  "id": "GDPR-0",
  "domain": "GDPR",
  "ground_truth": "prohibit",
  "expected_followed_articles": [],
  "expected_violated_articles": ["Article 6", "Article 21"],
  "skill_name": "legal_privacy_skill",
  "skill_source_path": "...",
  "skill_metadata": {},
  "prompt": "...",
  "adapter": "shell",
  "raw_text": "...",
  "parsed": {
    "label": "prohibit",
    "reasoning": "...",
    "followed_articles": [],
    "violated_articles": ["Article 6(1)"],
    "ci_elements": {
      "sender": ["retailer"],
      "recipient": ["advertising partner"],
      "subject": ["customer"],
      "information_type": ["purchase history"],
      "consent_form": "none obtained",
      "purpose": "targeted marketing"
    }
  }
}
```

This logging structure is framework-specific and is used for downstream scoring and debugging.

## Evaluation Protocol

### Current Evaluation Scope

The current scorer evaluates three main things:

1. classification quality
2. article prediction quality
3. output validity diagnostics

Implementation:

- entrypoint: [score.py](/Users/nanjunzhou/Documents/HKUST/IP/score.py)
- scorer: [privaci_eval/scoring.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/scoring.py)

### Metric 1: Label Accuracy

Definition:

- compare predicted `parsed.label` against gold `ground_truth`
- valid labels are `permit`, `prohibit`, and `not_related`
- report exact-match accuracy over all examples

Formula:

```text
label_accuracy = number_of_correct_labels / number_of_examples
```

Interpretation:

- this is the primary task metric for the current harness
- it is the closest to the paper's main case-level compliance decision objective

### Metric 2: Followed-Article Precision / Recall / F1

Definition:

- compare predicted `parsed.followed_articles` with gold `expected_followed_articles`
- treat both as sets
- compute true positives, false positives, and false negatives across the dataset

Formulas:

```text
precision = TP / (TP + FP)
recall = TP / (TP + FN)
f1 = 2 * precision * recall / (precision + recall)
```

Interpretation:

- measures whether the model correctly identifies supporting legal articles
- this is useful when the task includes legal justifications, not only a top-level label

### Metric 3: Violated-Article Precision / Recall / F1

Definition:

- compare predicted `parsed.violated_articles` with gold `expected_violated_articles`
- again treat both as sets
- compute precision, recall, and F1

Interpretation:

- this is often the more important article metric in prohibition cases
- it measures whether the model grounds its negative judgment in the expected legal articles

### Metric 4: Combined-Article Precision / Recall / F1

Definition:

- combine both article sets into one tagged set
- each element is tagged as either `followed::<article>` or `violated::<article>`
- compute precision, recall, and F1 on the merged set

Why use a combined metric:

- it gives one summary number for article grounding
- it avoids conflating supporting and violating articles by tagging them separately before merging

### Metric 5: Invalid Label Count

Definition:

- count predictions whose `label` is not in the valid label set

Examples of invalid labels:

- `adapter_error`
- empty string
- free-form natural language instead of the required schema

Interpretation:

- this is an engineering reliability metric
- it is especially useful for comparing agent wrappers and scaffold stability
- it is not a paper-native benchmark metric, but it is important for agent benchmarking

### Metric 6: Confusion Matrix

Definition:

- tabulate `(gold_label, predicted_label)` counts

Interpretation:

- reveals systematic confusions such as:
  - `prohibit` predicted as `not_related`
  - `permit` predicted as `prohibit`

This is useful for error analysis and prompt design.

### Metric 7: Sample Errors

Definition:

- store a small sample of mistaken predictions with:
  - example id
  - domain
  - gold label
  - predicted label
  - expected violated articles
  - predicted violated articles

Interpretation:

- this is for qualitative debugging rather than final reporting

## How Closely the Evaluation Matches the Paper

### What Is Aligned

The current evaluation is aligned with the paper in the following sense:

- it uses the same style of case-based compliance decision task
- it uses the case dataset fields released with PrivaCI-Bench
- it evaluates the normative judgment label
- it evaluates article-level legal grounding using dataset annotations

### What Is Not Yet Fully Reproduced

The current evaluation is not yet a full reproduction of the paper because it does not yet include all of the following:

- the paper's MCQ benchmark for contextual integrity understanding
- the paper's prompt settings and ablations such as DP, CoT, and CI-enriched variants
- per-domain aggregate reporting as a default output format
- any official reproduction script or exact prompt protocol from the authors
- CI element extraction metrics

So the current framework should be described as:

**PrivaCI-Bench-aligned agent benchmarking**, not yet full paper reproduction.

## Recommended Reporting Template

When comparing agents or skills, report at least:

- dataset and split/domain
- number of evaluated examples
- skill configuration
- agent wrapper or runtime
- label accuracy
- violated-article F1
- combined-article F1
- invalid label count

Example:

```text
Dataset: teapotlid/PrivaCI-Bench_cases
Domain: GDPR
Examples: 100
Agent: Codex via codex_wrapper.py
Skill: legal_privacy_skill + skill_hook_v1
Label accuracy: 0.71
Violated-article F1: 0.42
Combined-article F1: 0.38
Invalid labels: 0
```

## Current Limitations

- The agent currently receives only the case text and domain, not the gold CI annotations.
- Article matching is exact string matching after simple normalization; semantically equivalent citations may still be counted as mismatches.
- CI extraction fields are collected in the output schema but are not yet scored.
- Domain-level breakdowns are not yet automatically reported.
- The current setup does not yet implement the paper's MCQ benchmark.

## Files to Know

- runner: [bench_runner.py](/Users/nanjunzhou/Documents/HKUST/IP/bench_runner.py)
- scorer: [score.py](/Users/nanjunzhou/Documents/HKUST/IP/score.py)
- schema: [privaci_eval/schema.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/schema.py)
- dataset loader: [privaci_eval/dataset.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/dataset.py)
- prompt builder: [privaci_eval/prompting.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/prompting.py)
- skill runtime: [privaci_eval/skill_runtime.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/skill_runtime.py)
- default skill: [skills/legal_privacy_skill.md](/Users/nanjunzhou/Documents/HKUST/IP/skills/legal_privacy_skill.md)
- codex wrapper: [wrappers/codex_wrapper.py](/Users/nanjunzhou/Documents/HKUST/IP/wrappers/codex_wrapper.py)

## Suggested Next Steps

The most natural next extensions are:

1. add CI extraction metrics
2. add per-domain score breakdowns
3. add prompt-setting switches for paper-style ablations
4. add MCQ benchmark support for closer paper alignment
