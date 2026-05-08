# Exec Plan 0003: Compatibility Scoring

## Goal

Improve AOG scoring by adding an explicit compatibility term so that the system prefers not just individually plausible slot choices, but coherent combinations of trigger, evidence, norm, and procedure.

## Why

The current AOG pipeline already supports:

- candidate generation
- AOG assembly
- AOG scoring
- AOG search

But slot choices are still evaluated mostly independently. This can allow awkward combinations such as:

- weak triggers with strict evidence expectations
- punitive enforcement with weak appeal structure
- norm families that do not align well with the goal category

A compatibility term makes the system more like institutional design and less like slot stitching.

## Tasks

1. Define compatibility heuristics that are explicit and explainable.
2. Add `S_compat` to AOG scoring.
3. Update examples so the new score term is visible.
4. Keep harness docs aligned with the new scoring stage.
5. Re-run demos and smoke tests.

## Success criteria

- AOG scoring reports a compatibility term
- Search uses the updated score automatically
- Docs reflect the new scoring decomposition
- Demos still run end-to-end

## Non-goals

- full probabilistic graphical compatibility model
- learned compatibility model
- parameter-node search

## Notes

Start with hand-authored compatibility rules that are easy to inspect. Learned compatibility can come later.
