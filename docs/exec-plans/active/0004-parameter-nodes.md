# Exec Plan 0004: Parameter Nodes

## Goal

Introduce explicit parameter nodes into the charter AOG pipeline.

Parameters make a clause more than a structural skeleton. They encode operational thresholds and windows such as:

- check-in window
- appeal window
- repeat violation threshold
- evidence review window

## Why

AOG branches describe institutional structure, but real rules also need tunable values. Without parameters, the system can choose a rule family but cannot search over important design details.

## Tasks

1. Extend data templates with default parameter candidates.
2. Generate parameter candidates in the candidate generator layer.
3. Assemble selected parameter candidates into `CharterAOG.parameters` and parameter terminal nodes.
4. Add parameter-aware compatibility scoring.
5. Add parameter slot search.
6. Update docs and demos.

## Success criteria

- assembled AOGs include parameter values
- scoring reports still run end-to-end
- search can select among parameter candidates
- docs explain where parameters live and how they are used

## Non-goals

- continuous numerical optimization
- learned parameter policies
- full runtime compiler for parameterized rules

## Notes

Start with discrete parameter candidates. Continuous MCMC over thresholds can come later.
