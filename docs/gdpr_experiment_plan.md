# GDPR Experiment Plan

## Goal

Compare three baseline configurations on GDPR cases:

1. `no_skill`
2. `rag_only`
3. `skill_only`

## Baseline Definitions

### no_skill

- Uses [skills/no_skill.md](/Users/nanjunzhou/Documents/HKUST/IP/skills/no_skill.md)
- No retrieved legal context
- Relies mostly on the model's internal knowledge plus the benchmark output schema

### rag_only

- Uses the same minimal prompt as `no_skill`
- Adds retrieved context from [knowledge/gdpr_reference_db.jsonl](/Users/nanjunzhou/Documents/HKUST/IP/knowledge/gdpr_reference_db.jsonl)
- Tests whether lightweight statute retrieval improves legal grounding without a richer static skill

### skill_only

- Uses [skills/gdpr_compliance_skill.md](/Users/nanjunzhou/Documents/HKUST/IP/skills/gdpr_compliance_skill.md)
- No retrieval
- Tests whether a stronger domain-aware static skill improves outcomes

## Why These Baselines

This comparison isolates three effects:

- the agent's internal legal knowledge
- the effect of retrieval alone
- the effect of structured static instructions alone

## References Informing This Design

- [PrivaCI-Bench](https://aclanthology.org/2025.acl-long.518/) motivates the case-based legal compliance framing and CI-guided reasoning.
- [LegalBench-RAG](https://huggingface.co/papers/2408.10343) motivates evaluating retrieval as a separate component rather than assuming RAG always helps.
- [awesome-legal-skills](https://github.com/lawvable/awesome-legal-skills) shows that practical legal skills are often workflow-oriented and domain-specific rather than generic.
- [EDPB SME Data Protection Guide](https://www.edpb.europa.eu/sme-data-protection-guide/process-personal-data-lawfully_en) informs the lawful-basis and consent logic in the GDPR skill.
- [EUR-Lex GDPR text](https://eur-lex.europa.eu/LexUriServ/LexUriServ.do?uri=CELEX%3A32016R0679%3Aen%3ANOT) informs the article coverage in the local GDPR reference pack.

## Runner

Use:

- [experiments/run_gdpr_baselines.py](/Users/nanjunzhou/Documents/HKUST/IP/experiments/run_gdpr_baselines.py)

Example:

```bash
python3 experiments/run_gdpr_baselines.py \
  --dataset teapotlid/PrivaCI-Bench_cases \
  --domain GDPR \
  --adapter shell \
  --agent-command 'python3 wrappers/codex_wrapper.py' \
  --limit 20 \
  --output-dir runs/gdpr_baselines
```

## Recommended Mixed-Label Slice

The raw GDPR split is label-skewed in order: the early section is dominated by `prohibit`.

To build a more informative small-scale comparison set, first create a mixed subset:

```bash
python3 experiments/build_gdpr_mixed_subset.py \
  --dataset teapotlid/PrivaCI-Bench_cases \
  --domain GDPR \
  --per-label 3 \
  --output data/gdpr_mixed_eval.jsonl
```

Then run the baselines on that local file:

```bash
python3 experiments/run_gdpr_baselines.py \
  --dataset data/gdpr_mixed_eval.jsonl \
  --domain GDPR \
  --adapter shell \
  --agent-command 'python3 wrappers/codex_wrapper.py' \
  --limit 6 \
  --output-dir runs/gdpr_baselines_mixed
```
