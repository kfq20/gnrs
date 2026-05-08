# ARCHITECTURE

## Purpose

This project studies one bounded task:

```text
AtomicGoal -> Structured ClauseGraph -> Charter Text
```

The current system is intentionally split into layers so that agents can modify one layer without confusing another.

## Layers

1. `Representations`
   - `AtomicGoal`
   - `ClauseGraph`
   - `CharterAOG`
   - value vectors
   - parameter nodes and `theta`-like runtime values

2. `World Grounding`
   - TongWorld roles, actions, observables, evidence channels, scenes
   - data loaded from `data/world_model.json`

3. `Scoring`
   - goal coverage
   - world grounding
   - executability
   - procedural completeness
   - compatibility between chosen branches
   - value alignment

4. `Search`
   - local edits on clause graphs
   - MCMC-style acceptance
   - explicit move families and operator types

5. `Rendering`
   - current demo uses simple structured text output
   - future layer can generate polished charter prose

## Canonical representation direction

The MVP currently uses a flat typed `ClauseGraph`, but the canonical target representation is now the charter AOG documented in:

- `docs/design-docs/charter-aog-formulation.md`

The implementation scaffold lives in:

- `src/tongworld_charter/charter_aog.py`

The intended long-term flow is:

```text
AtomicGoal -> CharterAOG -> search/constraints -> structured clause -> rendered text
```

## Data source of truth

- `data/world_model.json`
- `data/seed_goals.json`
- `data/seed_templates.json`

`src/tongworld_charter/data_loader.py` is the bridge between repo data artifacts and runtime objects.

## Dependency direction

```text
data_loader -> representations -> world_model -> scoring -> search -> examples/tests
```

Keep data and scoring decoupled from demo code.

## Near-term architecture targets

- Add richer And-Or alternatives in `ClauseGraph`
- Add evaluation and regression tests
- Add project automation scripts for docs/index maintenance
