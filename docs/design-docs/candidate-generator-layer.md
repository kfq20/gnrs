# Candidate Generator Layer

## Purpose

The charter AOG defines the search space, but it does not itself provide enough variety.

The candidate generator layer solves this problem by producing slot-level candidates before scoring and search.

In other words, instead of asking one model to generate a whole charter clause, we generate candidates for each major AOG slot:

- scope
- trigger
- norm body
- evidence policy
- exception
- enforcement
- appeal

---

## Why this layer is necessary

Without a candidate generator layer, the system collapses into one of two weak modes:

1. a tiny hand-written template system with little variety
2. an end-to-end LLM text generator with weak structural control

This layer provides a middle path:

- keep AOG as the canonical target representation
- allow multiple sources to propose candidate subgraphs
- let search and constraints decide which candidates survive

---

## Interface

The current interface is centered on two objects:

### `SlotCandidate`

A single candidate for one slot or one slot fragment.

Fields:

- `slot_type`: which AOG slot or subslot it belongs to
- `label`: human-readable description
- `payloads`: terminal content items
- `source`: where the candidate came from
- `score_hint`: a heuristic prior score
- `selection_mode`: whether the slot is exclusive or set-like
- `metadata`: optional extra attributes

### `CandidateBundle`

A collection of candidates grouped by slot type for one goal.

---

## Current generators

### 1. `RuleBasedGenerator`

This generator uses current seed templates and direct goal information.

It is useful for:

- stable bootstrapping
- predictable initial candidates
- generating canonical options for current demo categories

Examples:

- template trigger
- template required actions
- template evidence atoms
- template exception/enforcement/appeal branches

### 2. `WorldDerivedGenerator`

This generator derives candidates from the TongWorld world model and the goal's grounded requirements.

It is useful for:

- checking that proposed content really exists in the environment
- producing grounded triggers
- producing grounded evidence atoms
- adding environment-specific exceptions or appeal routes

Examples:

- event trigger based on `Deliver` or `Harvest`
- evidence atoms from `task_log`, `owner_log`, `checkin_log`
- state-based exceptions from `fatigue`, `hp`, `state_log`

---

## How it fits the pipeline

```text
AtomicGoal + TongWorldModel
-> CandidateGenerators
-> SlotCandidate bundles
-> AOG assembly / search proposals
-> scoring + constraints
-> best CharterAOG
```

This means generation is now modular.

The system can later add more candidate sources without changing the scoring/search core.

---

## Future generators

The design explicitly leaves room for richer sources.

### `RetrievedTemplateGenerator`

This generator can retrieve similar normative patterns, procedure fragments, or charter skeletons from curated corpora.

Likely responsibilities:

- retrieve similar clause families
- propose exception patterns
- propose sanction ladders
- propose appeal structures

### `LLMGenerator`

This generator should not replace the whole system.

Its proper job is:

- parse fuzzy goal text into structured hints
- propose slot candidates or subgraphs
- suggest alternatives not covered by current rule libraries
- propose natural-language renderings later

The key design principle is:

> LLMs may propose candidates, but AOG constraints and search still choose the final clause.

---

## Current implementation location

- code: `src/tongworld_charter/candidate_generators.py`
- demo: `examples/show_candidates.py`

---

## Next implementation step

The next natural step is to connect `SlotCandidate` bundles to explicit AOG assembly operators, so that search can operate on branch choices rather than on plain string payloads.
