# Exec Plan 0006: Refined Operators

## Goal

Refine AOG search operators so the search process is no longer only family-level slot replacement.

## Why

The current search already distinguishes move families, but its actual proposal still usually means:

- choose one slot inside the family
- replace its candidate

The next step is to introduce more interpretable operator types, such as:

- parameter-only moves
- evidence-policy swap moves
- coordinated trigger-evidence moves
- coordinated norm-procedure moves

This will make the search process closer to structured graph editing.

## Tasks

1. Define explicit operator types.
2. Add at least one parameter-only operator.
3. Add at least one coordinated multi-slot operator.
4. Expose operator names in traces.
5. Update docs and validate the pipeline.

## Success criteria

- traces show operator types, not only family names
- search still runs end-to-end
- coordinated moves can improve difficult cases
- docs remain aligned with the implementation

## Non-goals

- full reversible-jump MCMC
- arbitrary graph topology surgery
- learned operator policies

## Notes

The immediate objective is better search-space structure, not maximal algorithmic sophistication.
