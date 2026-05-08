# AOG Assembly Layer

## Purpose

The candidate generator layer gives us slot-level candidate pieces.

The assembly layer turns those pieces into an instantiated `CharterAOG`.

This is the bridge between:

```text
candidate bundles
```

and:

```text
concrete charter graph instances that search can later mutate
```

---

## Pipeline position

```text
AtomicGoal + TongWorldModel
-> CandidateGenerators
-> CandidateBundle
-> AOGAssembler
-> initial CharterAOG
-> future graph search / scoring / constraints
```

---

## What the assembler currently does

The current baseline assembler is intentionally simple.

For each high-level slot, it chooses one best candidate by `score_hint`.

### Scope

It builds:

- role set
- scene set
- object set

from the strongest candidates available.

### Trigger

It chooses one trigger family candidate among:

- event trigger
- time trigger
- state trigger

### Norm body

It chooses one norm family candidate among:

- obligation
- prohibition
- mixed norm

If the norm is mixed, it can also attach required and forbidden action payloads.

### Evidence policy

It chooses:

- one evidence policy candidate if available
- one evidence atom candidate bundle

### Procedure

It creates explicit branches for:

- exceptions
- enforcement
- appeal

and attaches the strongest available candidates under each branch.

---

## Why assembly is a separate layer

This separation matters because it keeps the project modular.

- candidate generators are free to propose many options
- assembly decides how to instantiate an initial graph
- future search can then modify the instantiated graph

Without this layer, the system would blur together:

- proposal generation
- graph construction
- search

That would make it harder to evolve the architecture.

---

## Current simplifications

This first assembler is still only a baseline.

### It does not yet

- reason jointly over candidate compatibility
- perform combinatorial branch selection
- optimize branch combinations by full score
- attach explicit parameter nodes
- enforce deeper branch-level logical constraints

### It does do

- create a structurally coherent initial AOG
- preserve which slot candidates were selected
- give us a concrete object for future graph search

---

## Current implementation

- code: `src/tongworld_charter/aog_assembly.py`
- demo: `examples/show_assembled_aog.py`

---

## Next step after assembly

Once the initial AOG exists, the next natural step is:

1. define graph-edit operators on instantiated AOGs
2. score instantiated AOGs directly
3. run MCMC-style search over graph structures rather than over flat clause strings

This will complete the transition from the old ClauseGraph MVP to a true AOG-centered pipeline.
