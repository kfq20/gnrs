# Exec Plan 0005: Search Space Deepening

## Goal

Deepen the AOG search space and move design before introducing any LLM-based proposal source.

## Why

The project already has:

- AOG formulation
- candidate generation
- AOG assembly
- AOG scoring
- compatibility scoring
- parameter nodes
- baseline AOG search

The next bottleneck is not lack of LLMs. It is that the current move space is still too shallow and too random.

A stronger search space will make later LLM or retrieval proposal sources cleaner and more useful.

## Tasks

1. Formalize move families over AOG state.
2. Distinguish structural moves from parameter moves.
3. Add lightweight targeted proposal logic based on score breakdowns.
4. Document the AOG state space and move space explicitly.
5. Re-run demos and smoke tests.

## Success criteria

- search code exposes explicit move families
- the design is documented in the repo
- future proposal sources can plug into the move framework cleanly
- demos/tests still pass

## Non-goals

- no LLM proposal integration yet
- no learned proposal distribution yet
- no continuous optimization yet

## Notes

This step is about making the search space explicit, modular, and inspectable.
