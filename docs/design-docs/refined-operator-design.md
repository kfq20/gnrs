# Refined Operator Design

## Purpose

This document refines the search-space view from coarse move families to more specific operator types.

Move families answer:

- which institutional region of the clause is being edited?

Operator types answer:

- what specific edit pattern is being proposed?

---

## 1. Operator hierarchy

We distinguish two levels.

### Level 1: move family

- trigger
- norm
- evidence
- procedure
- scope

### Level 2: operator type

Examples:

- `replace_slot_candidate`
- `parameter_only_move`
- `evidence_policy_swap`
- `coordinated_trigger_evidence_move`
- `coordinated_norm_procedure_move`

This gives traces a more meaningful interpretation.

---

## 2. Operator types

### 2.1 `replace_slot_candidate`

The baseline operator.

Effect:

- choose one slot
- replace its current candidate with another candidate for the same slot

### 2.2 `parameter_only_move`

Effect:

- choose one parameter slot only
- replace its current parameter candidate

Use case:

- refine windows and thresholds without changing institutional branch families

### 2.3 `evidence_policy_swap`

Effect:

- switch between evidence policy candidates such as:
  - multi-evidence-and
  - multi-evidence-or

Use case:

- adjust strictness of evidence requirements while holding atoms fixed

### 2.4 `coordinated_trigger_evidence_move`

Effect:

- jointly replace one trigger slot and one evidence-related slot

Use case:

- when trigger semantics and evidence semantics must move together
- for example, replacing a weak time trigger with an event trigger and adjusting evidence policy accordingly

### 2.5 `coordinated_norm_procedure_move`

Effect:

- jointly replace one norm-related slot and one procedure-related slot

Use case:

- when obligations/prohibitions should co-evolve with enforcement or appeal strength

---

## 3. Why coordinated moves matter

Some coherence failures are hard to fix one slot at a time.

Examples:

- a trigger may only become reasonable if evidence changes too
- a stronger sanction may only make sense together with a stronger appeal path
- a mixed norm may require a different enforcement family than an obligation-only norm

Coordinated moves are a lightweight step toward richer graph editing.

---

## 4. Immediate implementation target

The immediate target is modest.

Implement at least:

- one parameter-only operator
- one coordinated trigger-evidence operator
- traces that record both move family and operator type

This is enough to deepen the search space while keeping the code understandable.
