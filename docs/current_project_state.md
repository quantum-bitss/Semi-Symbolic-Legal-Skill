# Current Project State

## Goal

This project evaluates a GDPR-focused legal skill on PrivaCI-Bench-style case
classification. The current implementation is a semi-symbolic pipeline:

1. use an LLM extractor to convert a case into structured GDPR facts;
2. apply deterministic article rules over those facts;
3. output the benchmark JSON prediction schema.

The project no longer attempts to run the full 3,137-example GDPR split because
that is too expensive for the available Codex quota.

## Core Skill Design

The main skill is implemented as a fact-extraction plus rule-evaluation system.

- `skills/gdpr_fact_extraction_skill.md`: prompt used by the extractor to
  identify GDPR-relevant structured facts.
- `wrappers/gdpr_facts_schema.json`: JSON schema for the extracted fact record.
- `wrappers/gdpr_rule_wrapper.py`: wrapper called by the benchmark harness. It
  extracts facts with Codex, evaluates rules, and emits benchmark predictions.
- `privaci_eval/gdpr_rule_engine.py`: deterministic GDPR article rules.

The core workflow is:

```text
case text
  -> GDPR fact extractor
  -> structured facts
  -> deterministic article rules
  -> label + followed/violated articles + CI fields
```

The implemented rules cover the 45 main GDPR articles observed in the local
PrivaCI-Bench GDPR split, but the strongest/most quota-efficient focus remains
the Phase 1 + Phase 2.3 core article set:

```text
5, 6, 7, 8, 9,
12, 13, 14, 15, 16, 17, 21, 22,
24, 25, 26, 27, 28, 30, 31,
32, 33, 34, 35,
37, 38, 39,
44, 45, 46
```

## Benchmark Harness

Core framework files:

- `bench_runner.py`: entry point for running a dataset through an adapter.
- `privaci_eval/cli.py`: benchmark loop, prompt construction, retrieval
  injection, and output JSONL writing.
- `privaci_eval/dataset.py`: local JSONL / Hugging Face dataset loading.
- `privaci_eval/prompting.py`: prompt assembly.
- `privaci_eval/retrieval.py`: simple keyword-overlap RAG retrieval.
- `privaci_eval/scoring.py`: label and article-level scoring.
- `score.py`: scoring CLI.

Agent wrappers:

- `wrappers/codex_wrapper.py`: generic Codex baseline wrapper.
- `wrappers/gdpr_rule_wrapper.py`: our GDPR rule-skill wrapper.
- `wrappers/claude_code_wrapper.py`: placeholder/adapter for Claude Code.
- `wrappers/openclaw_wrapper.py`: placeholder/adapter for OpenClaw.

Experiment utilities:

- `experiments/prepare_gdpr_focus_eval.py`: builds the 666-example focus set and
  reuses existing clean predictions.
- `experiments/build_gdpr_high_accuracy_subset.py`: builds the 450-example
  high-accuracy subset.
- `experiments/run_resumable_benchmark.py`: resumable batch runner for baselines.
- `experiments/combine_gdpr_focus_predictions.py`: combines reused and newly-run
  focus predictions.
- `experiments/summarize_gdpr_baseline_results.py`: creates summary tables from
  score JSON files.

## Data Kept After Cleanup

- `data/gdpr_full.jsonl`: local full GDPR split export.
- `data/gdpr_focus_core30_eval.jsonl`: 666-example quota-efficient focus subset.
- `data/gdpr_focus_core30_highacc_450.jsonl`: 450-example high-accuracy subset.
- `data/gdpr_highacc_450_agent_only_remaining_latest.jsonl`: remaining cases if
  agent-only baseline is resumed later.

## Current Results

Full focus subset, our skill:

- predictions: `runs/gdpr_focus_core30_predictions.jsonl`
- summary: `runs/gdpr_focus_core30_predictions.summary.json`
- examples: 666
- label accuracy: 0.9099
- violated article F1: 0.4984
- combined article F1: 0.4689

High-accuracy 450 subset, our skill:

- predictions: `runs/gdpr_focus_core30_highacc_450_skill.jsonl`
- summary: `runs/gdpr_focus_core30_highacc_450_skill.summary.json`
- examples: 450
- label accuracy: 1.0000
- violated article F1: 0.5133
- combined article F1: 0.4897

High-accuracy 450 subset, agent-only partial:

- predictions: `runs/gdpr_highacc_450_agent_only_combined_latest.jsonl`
- summary: `runs/gdpr_highacc_450_agent_only_combined_latest.summary.json`
- examples completed: 395 / 450
- label accuracy: 0.9747
- violated article F1: 0.2354
- combined article F1: 0.2191

## Quota-Saving Recommendation

Do not continue full-split evaluation. Future comparisons should use smaller
balanced slices:

- `100-150` examples for quick smoke comparisons;
- `200-300` examples for ablations;
- `450` examples only for final baseline tables.

For agent-only and RAG-only baselines, use `experiments/run_resumable_benchmark.py`
and stop at the first quota failure. Always merge clean partial predictions and
regenerate a remaining-todo file before resuming.
