# AOG Scoring Layer

## Purpose

The original MVP scored a flat `ClauseGraph`.

Now that the project has:

- an explicit charter AOG formulation
- slot-level candidate generators
- an AOG assembly layer

we need scoring to operate on instantiated `CharterAOG` objects directly.

---

## Why AOG scoring is different

Flat clause scoring treated the clause as a bag of fields.

AOG scoring instead treats the clause as a structured object whose content is distributed across:

- scope subgraphs
- trigger branches
- norm branches
- evidence strategy and atoms
- procedural branches

This shift matters because future graph search will edit the graph itself, not only replace flat strings.

---

## Current scoring dimensions

The current AOG scoring keeps the same five top-level dimensions as the MVP:

```text
J(c; g, w) =
  alpha_1 * S_goal
+ alpha_2 * S_ground
+ alpha_3 * S_exec
+ alpha_4 * S_proc
+ alpha_5 * S_value
```

where scoring is now computed from the instantiated `CharterAOG`.

### `S_goal`

Checks whether required and forbidden actions implied by the goal appear in the AOG's norm-related terminals.

### `S_ground`

Checks whether evidence atoms, roles, scenes, and required observables are grounded in the TongWorld world model.

### `S_exec`

Checks whether action-like payloads inside triggers and norm terminals map to TongWorld action primitives.

### `S_proc`

Checks whether the AOG contains exception, enforcement, and appeal branches.

### `S_value`

Compares the goal value vector and the assembled graph value vector.

---

## Hard constraints

The same hard-constraint idea remains:

```text
GoalAlignment >= 0.99
WorldGrounding >= 0.60
Executability >= 0.60
```

If these fail, the score is penalized.

---

## Current implementation

- code: `src/tongworld_charter/aog_scoring.py`
- example: `examples/show_aog_scoring.py`

---

## Why this step matters

This is the bridge from:

- old clause-string scoring

to:

- graph-structured search over AOGs

Without AOG scoring, future search operators would still need to project back into the old flat representation.

With AOG scoring, the next step is clear:

1. define graph-edit operators on `CharterAOG`
2. evaluate each proposed graph directly
3. run MCMC-style search in AOG space

---

## Current limitation

This scoring is still a first pass.

It does not yet:

- score branch compatibility jointly
- use parameter nodes
- distinguish evidence policy quality from evidence atom quality in a sophisticated way
- reason over alternative branch sets probabilistically

But it is already enough to move the project's core evaluation object from flat clauses to AOG instances.
