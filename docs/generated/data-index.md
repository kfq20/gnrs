# Data Index

## Canonical runtime data

- `data/world_model.json`
  - TongWorld runtime vocabulary for the MVP
  - roles, actions, observables, evidence channels, scenes, organization types

- `data/seed_goals.json`
  - demo atomic goals used by examples and tests

- `data/seed_templates.json`
  - seed clause structures keyed by goal category

## Phase-1 canonical planning data

- `data/atomic_goal_pilot_v1.json`
  - canonical phase-1 pilot atomic goal set
  - validation corpus for schema/taxonomy/methodology before full 20+ expansion

- `data/atomic_goal_library_v1.json`
  - phase-1 canonical atomic goal library with 20+ structured examples
  - delivery-grade dataset for the 4/10-4/23 first-stage task

- `data/environment_constraints_v1.json`
  - phase-2 environment constraint base for charter generation
  - defines family-level role/action/observable/evidence/scene requirements

## Runtime bridge

- `src/tongworld_charter/data_loader.py`
  - loads JSON files from `data/`

- `src/tongworld_charter/world_model.py`
  - converts JSON artifacts into `TongWorldModel`, `AtomicGoal`, and `ClauseGraph`

## Generated planning support

- `docs/generated/atomic-goal-compatibility-mapping.md`
  - field-level mapping from canonical atomic goals to the current runtime `AtomicGoal` shape
- `docs/generated/atomic-goal-classification-list.md`
  - classification list grouped by scene family, runtime category, and CUV value level
- `docs/generated/charter-element-environment-mapping.md`
  - mapping from charter elements to environment requirements
- `docs/generated/field-glossary-zh.md`
  - Chinese glossary for data keys, world-model vocabulary, environment constraints, AOG fields, and scoring fields
