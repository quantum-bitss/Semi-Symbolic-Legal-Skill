# GDPR Phase 1 Engine

## Scope

This engine implements the first executable version of the GDPR rule pipeline:

1. extract structured facts from the case
2. evaluate a core set of GDPR rules
3. aggregate rule hits into benchmark output JSON

## Covered Articles

Phase 1 covers:

- Article 5
- Article 6
- Article 7
- Article 9
- Article 21
- Article 28
- Article 32
- Article 33
- Article 34
- Article 35

## Components

- fact extraction skill: [skills/gdpr_fact_extraction_skill.md](/Users/nanjunzhou/Documents/HKUST/IP/skills/gdpr_fact_extraction_skill.md)
- extraction schema: [wrappers/gdpr_facts_schema.json](/Users/nanjunzhou/Documents/HKUST/IP/wrappers/gdpr_facts_schema.json)
- rule engine: [privaci_eval/gdpr_rule_engine.py](/Users/nanjunzhou/Documents/HKUST/IP/privaci_eval/gdpr_rule_engine.py)
- benchmark-compatible wrapper: [wrappers/gdpr_rule_wrapper.py](/Users/nanjunzhou/Documents/HKUST/IP/wrappers/gdpr_rule_wrapper.py)

## How It Runs

The wrapper ignores the high-level decision prompt and reuses only the case payload.

It then:

1. extracts facts with Codex using the fact schema
2. runs local Python rules
3. returns the final benchmark JSON

## Example

```bash
python3 bench_runner.py \
  --dataset data/sample_cases.jsonl \
  --domain GDPR \
  --adapter shell \
  --agent-command 'python3 wrappers/gdpr_rule_wrapper.py' \
  --skill-file skills/no_skill.md \
  --limit 1 \
  --output runs/gdpr_rule_smoke.jsonl
```

This gives a benchmark-compatible result while shifting most of the decision logic into local code instead of a single prompt.
