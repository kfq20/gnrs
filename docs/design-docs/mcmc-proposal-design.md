# MCMC Proposal Design

## Purpose

This document makes the current AOG search space more explicit before any LLM-based proposal source is introduced.

The key idea is:

- the search state is an instantiated charter AOG induced by chosen slot candidates
- proposals should be organized into interpretable move families
- acceptance should remain score-driven and inspectable

---

## 1. Search state

The effective search state is:

```text
x_t = (preferred slot assignments, assembled CharterAOG, score)
```

More concretely:

```text
x_t = (sigma_t, c_t, J_t)
```

where:

- `sigma_t`: the selected candidate for each searchable slot
- `c_t`: the assembled `CharterAOG`
- `J_t`: the current score breakdown

This is not yet a full free-form graph edit sampler. It is a structured sampler over branch assignments that induce graph instances.

---

## 2. Move families

We distinguish several move families.

### 2.1 Trigger moves

Operate on:

- `EVENT_TRIGGER`
- `TIME_TRIGGER`
- `STATE_TRIGGER`
- `TRIGGER_PARAMETER`

Typical effects:

- replace trigger family
- replace trigger candidate text
- adjust trigger window / deadline parameter

### 2.2 Norm moves

Operate on:

- `OBLIGATION`
- `PROHIBITION`
- `MIXED_NORM`
- `REQUIRED_ACTION`
- `FORBIDDEN_ACTION`

Typical effects:

- switch norm family
- replace required action proposal
- replace forbidden action proposal

### 2.3 Evidence moves

Operate on:

- `EVIDENCE_ATOM`
- `SINGLE_EVIDENCE`
- `MULTI_EVIDENCE_AND`
- `MULTI_EVIDENCE_OR`

Typical effects:

- replace evidence atom set
- replace evidence policy

### 2.4 Procedure moves

Operate on:

- `EXCEPTION`
- `ENFORCEMENT`
- `APPEAL`
- `ENFORCEMENT_PARAMETER`
- `APPEAL_PARAMETER`

Typical effects:

- change exception family
- change enforcement family
- change appeal family
- change repeat threshold
- change appeal window

### 2.5 Scope moves

Operate on:

- `ROLE_SET`
- `SCENE_SET`
- `OBJECT_SET`

Typical effects:

- replace a grounded scope candidate with a goal-derived scope candidate
- tighten or loosen the governed object set

---

## 3. Proposal mechanism

The previous baseline search sampled directly from searchable slots.

The refined design first samples a move family, then a slot inside that family, then an alternative candidate.

### Step 1: choose move family

```text
m ~ p(m | state)
```

### Step 2: choose target slot inside family

```text
s ~ p(s | m, state)
```

### Step 3: choose alternative candidate

```text
c' ~ q(c' | s, state)
```

### Step 4: assemble and score

```text
sigma' -> CharterAOG' -> J(c')
```

### Step 5: accept or reject

```text
P(accept) = min(1, exp((J(c') - J(c)) / T))
```

---

## 4. Targeted proposal intuition

The search should eventually become mildly diagnosis-aware.

Examples:

- if `executability` is low, increase weight on trigger and norm moves
- if `world_grounding` is low, increase weight on evidence and scope moves
- if `procedural` is low, increase weight on procedure moves
- if `compatibility` is low, increase weight on parameter and evidence/procedure coordination moves

This is still heuristic, but it is more principled than uniform random slot replacement.

---

## 5. Why this matters before LLM integration

If the move space is poorly defined, an LLM proposal source only adds noise.

By making move families explicit first, later proposal sources can plug into a stable architecture:

- rule-based proposals
- world-derived proposals
- retrieved template proposals
- LLM proposals

All of them can become interchangeable sources for the same move framework.

---

## 6. Current implementation target

The near-term goal is not a perfect sampler.

It is a better organized search baseline with:

- explicit move families
- clearer traces
- better future extensibility

That is the correct next step for the harness project.
