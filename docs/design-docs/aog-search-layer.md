# AOG Search Layer

## Purpose

This layer moves search from the old flat clause representation into AOG space.

The current search loop no longer mutates a flat `ClauseGraph`. Instead, it mutates slot-level branch choices that define an instantiated `CharterAOG`.

---

## Search state

The current search state is:

```text
x_t = preferred slot candidate assignment
```

Given:

- an `AtomicGoal`
- a `TongWorldModel`
- a `CandidateBundle`

we can re-assemble a `CharterAOG` from the current preferred slot assignments and score it directly.

Thus the effective search loop is:

```text
preferred slot choices
-> assemble CharterAOG
-> score CharterAOG
-> accept / reject update
```

---

## Current operators

The first baseline operators are slot-level branch replacements.

At each step:

1. choose one searchable slot type
2. choose an alternative candidate for that slot
3. re-assemble the AOG
4. score the new AOG
5. accept or reject by MCMC-style rule

Searchable slots currently include:

- trigger families
- norm families
- required/forbidden action candidates
- evidence atoms and evidence policies
- exception candidates
- enforcement candidates
- appeal candidates
- role/scene/object sets

---

## Acceptance rule

Given current score `J(c)` and proposed score `J(c')`:

```text
P(accept) = min(1, exp((J(c') - J(c)) / T))
```

This keeps the same search philosophy as the original MVP, but now the object being explored is an instantiated AOG.

---

## Why this matters

This is the first point where the project's search logic truly becomes AOG-centered.

We now have all of the following in one line:

- AOG formulation
- candidate generation
- AOG assembly
- AOG scoring
- AOG search

The remaining work is to make these layers richer, not to rethink the basic architecture.

---

## Current limitation

The current AOG search is still a lightweight baseline.

It does not yet:

- perform compatibility-aware joint selection across multiple slots
- add/remove parameter nodes
- edit internal graph topology beyond slot substitution
- search over deeper subgraph composition inside evidence or procedure branches

It is best understood as:

> MCMC over slot assignments that induce an AOG

rather than a full general graph-edit sampler.

The latest refinement adds explicit operator types, including:

- `replace_slot_candidate`
- `parameter_only_move`
- `evidence_policy_swap`
- `coordinated_trigger_evidence_move`

so the search space is now more structured than plain family-level replacement.

---

## Current implementation

- code: `src/tongworld_charter/aog_search.py`
- example: `examples/show_aog_search.py`

---

## Next likely extension

The next extensions should be one or more of:

1. compatibility-aware scoring between chosen branches
2. parameter node search
3. explicit subgraph-level edit operators
4. LLM or retrieval generators that produce richer alternative branches
