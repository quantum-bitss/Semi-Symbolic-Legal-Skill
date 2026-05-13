# Semi-Symbolic Legal Skill for GDPR Compliance

This repository contains a lightweight GDPR legal skill for PrivaCI-Bench-style
privacy compliance evaluation. The main idea is to separate legal reasoning into
two stages:

1. An LLM extracts structured GDPR-relevant facts from a natural-language privacy
   case.
2. A deterministic rule engine maps those facts to GDPR article predictions and
   a final compliance label.

This semi-symbolic design is intended to improve article grounding. In other
words, the system should not only decide whether a case is `permit`,
`prohibit`, or `not_related`, but also identify the relevant violated and
followed GDPR articles.

## Repository Layout

- `bench_runner.py`: command-line entry point for running the benchmark harness.
- `score.py`: command-line entry point for scoring JSONL predictions.
- `privaci_eval/`: dataset loading, prompt construction, adapters, retrieval,
  scoring, and the GDPR rule engine.
- `skills/`: static prompt skills, including the GDPR compliance and GDPR fact
  extraction skills.
- `wrappers/`: wrappers for local CLI agents, OpenAI Responses API calls, and
  the GDPR fact-extraction-plus-rule pipeline.
- `knowledge/`: small legal reference files used by retrieval baselines.
- `examples/`: minimal wrappers/hooks for smoke testing.
- `data/sample_cases.jsonl`: tiny sample data for local testing.

Generated reports, meeting minutes, full benchmark runs, and local experimental
outputs are intentionally excluded from the repository.

## Installation

Use Python 3.10+ if possible.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

The core rule engine itself only uses the Python standard library. The
`datasets` dependency is needed when loading the Hugging Face PrivaCI-Bench
dataset, and `matplotlib` is only needed for optional analysis scripts.

## Quick Smoke Test

Run the harness with the deterministic mock adapter:

```bash
python3 bench_runner.py \
  --dataset data/sample_cases.jsonl \
  --domain GDPR \
  --adapter mock \
  --skill-file skills/gdpr_compliance_skill.md \
  --limit 2 \
  --output runs/mock_local.jsonl
```

Score the output:

```bash
python3 score.py \
  --input runs/mock_local.jsonl \
  --summary-output runs/mock_local.summary.json
```

## Running an Agent-Only Baseline

The harness can call any command-line agent through the `shell` adapter. The
agent command receives the full rendered prompt on stdin and should print a JSON
prediction on stdout.

Example with the OpenAI Responses API wrapper:

```bash
export OPENAI_API_KEY='your-api-key'
export OPENAI_MODEL='gpt-5.4-mini'

python3 bench_runner.py \
  --dataset data/sample_cases.jsonl \
  --domain GDPR \
  --adapter shell \
  --agent-command 'python3 wrappers/openai_api_wrapper.py' \
  --skill-file skills/gdpr_compliance_skill.md \
  --limit 2 \
  --output runs/openai_agent_only.jsonl
```

Example with Codex CLI:

```bash
python3 bench_runner.py \
  --dataset data/sample_cases.jsonl \
  --domain GDPR \
  --adapter shell \
  --agent-command 'python3 wrappers/codex_wrapper.py' \
  --skill-file skills/gdpr_compliance_skill.md \
  --limit 2 \
  --output runs/codex_agent_only.jsonl
```

`wrappers/codex_wrapper.py` defaults to a built-in `codex exec` command. Set
`CODEX_CMD` if you need to override that command.

## Running the GDPR Skill Pipeline

The main skill pipeline is implemented by `wrappers/gdpr_rule_api_wrapper.py`
and `wrappers/gdpr_rule_wrapper.py`.

For API-backed fact extraction:

```bash
export OPENAI_API_KEY='your-api-key'
export OPENAI_MODEL='gpt-5.4-mini'

python3 bench_runner.py \
  --dataset data/sample_cases.jsonl \
  --domain GDPR \
  --adapter shell \
  --agent-command 'python3 wrappers/gdpr_rule_api_wrapper.py' \
  --skill-file skills/no_skill.md \
  --limit 2 \
  --output runs/gdpr_rule_api.jsonl
```

For Codex CLI-backed fact extraction:

```bash
python3 bench_runner.py \
  --dataset data/sample_cases.jsonl \
  --domain GDPR \
  --adapter shell \
  --agent-command 'python3 wrappers/gdpr_rule_wrapper.py' \
  --skill-file skills/no_skill.md \
  --limit 2 \
  --output runs/gdpr_rule_codex.jsonl
```

The rule pipeline ignores the outer prompt skill and instead performs its own
two-stage process:

1. Parse the benchmark case from the harness prompt.
2. Build a fact-extraction prompt from `skills/gdpr_fact_extraction_skill.md`.
3. Constrain the extractor output with `wrappers/gdpr_facts_schema.json`.
4. Evaluate facts with `privaci_eval/gdpr_rule_engine.py`.
5. Return the normalized prediction JSON.

## Deploying the Skill in a Real Agent

There are two practical integration patterns.

### Option 1: Use the Provided Wrapper as an Agent Tool

Expose `wrappers/gdpr_rule_api_wrapper.py` or `wrappers/gdpr_rule_wrapper.py` as
a command-line tool inside your agent runtime. The tool contract is simple:

- stdin: a prompt containing an `Input case:` section with a JSON case object.
- stdout: a JSON prediction with `label`, `reasoning`, `followed_articles`,
  `violated_articles`, and `ci_elements`.

This is the easiest way to deploy the skill into systems that can call shell
tools. The agent only needs to pass the case to the wrapper and use the returned
JSON as the compliance judgment.

### Option 2: Embed the Skill Natively

If you are integrating into an agent server or application backend, call the
components directly:

```python
from pathlib import Path

from privaci_eval.gdpr_rule_engine import aggregate_decision, evaluate_rules
from wrappers.gdpr_rule_wrapper import build_extraction_prompt
from wrappers.openai_responses_client import call_responses_json, load_schema

case_payload = {
    "domain": "GDPR",
    "case_content": "A company shares location data with an ad partner without valid consent.",
}

facts = call_responses_json(
    prompt=build_extraction_prompt(case_payload),
    schema=load_schema(Path("wrappers/gdpr_facts_schema.json")),
    schema_name="gdpr_fact_record",
    instructions="Extract the GDPR fact record according to the supplied skill and schema.",
)

rule_hits = evaluate_rules(facts)
prediction = aggregate_decision(facts, rule_hits)
```

In a production agent, the fact extractor can be any model that reliably returns
the schema in `wrappers/gdpr_facts_schema.json`. The deterministic rule engine
then provides stable article grounding over the extracted facts.

## Retrieval Baseline

To compare against a lightweight RAG baseline, pass a retrieval database:

```bash
python3 bench_runner.py \
  --dataset data/sample_cases.jsonl \
  --domain GDPR \
  --adapter shell \
  --agent-command 'python3 wrappers/openai_api_wrapper.py' \
  --skill-file skills/gdpr_compliance_skill.md \
  --retrieval-db knowledge/gdpr_reference_db.jsonl \
  --retrieval-top-k 3 \
  --limit 2 \
  --output runs/openai_rag_only.jsonl
```

## Output Format

Wrappers should return a JSON object like:

```json
{
  "label": "prohibit",
  "reasoning": "The case involves personal data sharing without valid consent or another lawful basis.",
  "followed_articles": [],
  "violated_articles": ["Article 6", "Article 7"],
  "ci_elements": {
    "sender": ["Example Mobile App"],
    "recipient": ["Advertising Partner"],
    "subject": ["Users"],
    "information_type": ["Location Data"],
    "consent_form": "None",
    "purpose": "Targeted advertising"
  }
}
```

## Scoring

The scorer reports:

- label accuracy
- followed-article precision, recall, and F1
- violated-article precision, recall, and F1
- combined article precision, recall, and F1
- a simple confusion matrix and sample errors

```bash
python3 score.py \
  --input runs/gdpr_rule_api.jsonl \
  --summary-output runs/gdpr_rule_api.summary.json
```

## Notes

This repository is a research prototype. The rule engine is designed for
PrivaCI-Bench-style GDPR cases and should not be interpreted as complete legal
advice or a full formalization of the GDPR.
