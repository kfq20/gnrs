# TongWorld Charter Harness

Harness-style project scaffold for the TongWorld task:

> atomic management goal -> structured organizational charter clause

This repository treats the codebase as the record system. The MVP is already vendored under `src/tongworld_charter/`, while `docs/` stores plans, architecture, product specs, and references for future agent runs.

## Current status

- Baseline structured-search MVP is present.
- Core demo knowledge now lives in versioned JSON under `data/`.
- Harness-oriented docs scaffold is present.
- Next step is to replace hard-coded world/seed data with explicit datasets and richer AOG search.

## Quick start

```bash
cd tongworld_charter_harness
python3 examples/run_mvp.py
```

## Data files

- `data/world_model.json`: TongWorld roles, actions, observables, evidence, scenes.
- `data/seed_goals.json`: current atomic goal fixtures.
- `data/seed_templates.json`: current clause seed templates by goal category.
- `data/atomic_goal_pilot_v1.json`: first pilot set used to validate schema and method.
- `data/atomic_goal_library_v1.json`: full phase-1 canonical library with 20+ atomic goals.

## GNRS paper (EMNLP 2026 in progress)

The harness is also the experiment platform for an EMNLP 2026 long paper draft:
**Grounded Normative Rule Synthesis (GNRS)**. Paper-specific code and design docs live
under `paper/`:

- `paper/EXPERIMENT_DESIGN.md` — frozen v2 spec (task, methods, metrics, statistical tests).
- `paper/OUTLINE.md` — 8-page paper outline.
- `paper/BASELINES_AND_EVAL.md` — baseline prompts, evaluation protocol, codex build list.
- `paper/CHANGELOG_v1_to_v2.md` — why the framing shifted from systems-paper to
  task+benchmark+analysis.
- `paper/D2_FIXUP_BRIEF.md` — current sprint task brief for codex.

### Configuring the LLM relay

LLM calls go through an OpenAI-compatible relay. Two ways to point the harness at yours:

1. **Recommended.** Export environment variables before running:
   ```bash
   export OPENAI_API_KEY="<your-key>"
   export OPENAI_BASE_URL="<your-relay-base-url>"
   export OPENAI_MODEL="gpt-4o-mini"   # optional, default cheap model
   ```
2. **Fallback (developer convenience).** Drop a small script with the same shape as
   `test_openai.py` (a sibling-of-this-repo file in the original author's setup) and point
   `paper/configs/main.yaml::llm.proxy_path` at it. The harness reads `api_key` and
   `base_url` from that file via AST. Any file matching `test_openai*.py` is gitignored
   to prevent accidentally committing keys.

### Running the dev gate

```bash
PYTHONPATH=src:. python3 -m paper.run_all --experiment dev \
    --methods M,B1,B2 --seeds 17,23 --model gpt-4o-mini
PYTHONPATH=src:. python3 -m paper.eval.dev_validation --runs paper/runs/dev
```

`paper/runs/` holds experiment artifacts and is gitignored.
