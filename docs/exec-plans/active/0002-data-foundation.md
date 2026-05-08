# Exec Plan 0002: Data Foundation

## Goal

Replace the hard-coded TongWorld world model, demo goals, and seed clause templates with versioned data files under `data/`.

## Why

This is the next harness-style step after bootstrap:

- project knowledge becomes explicit and versioned
- the MVP becomes easier for agents to inspect and modify
- environment grounding is no longer hidden in Python constants
- later work on retrieval, scoring, and evaluation can reuse the same artifacts

## Tasks

1. Define JSON structures for:
   - `world_model.json`
   - `seed_goals.json`
   - `seed_templates.json`
2. Implement a data loader module.
3. Refactor `world_model.py` to build objects from those files.
4. Update demos/tests to use the data layer.
5. Document the resulting structure.

## Success criteria

- no core world/goal/template knowledge is hard-coded in Python constants
- `examples/run_mvp.py` still runs end-to-end
- smoke tests still pass
- `data/` becomes the single source of truth for current demo knowledge

## Risks

- overengineering schemas too early
- breaking demo paths while refactoring imports

## Notes

Keep the schema minimal and aligned with the current MVP. Do not expand scope to full legal corpora yet.
