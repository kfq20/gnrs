# Compatibility Scoring Extension

## Purpose

This extension adds a new term to AOG scoring:

```text
S_compat(c)
```

The goal is to prefer not just individually plausible slot choices, but coherent institutional combinations.

---

## Why compatibility is needed

A clause can be locally valid but globally awkward.

Examples:

- a time-triggered attendance rule without attendance evidence
- a property rule without owner-sensitive evidence
- a punitive branch without a meaningful appeal route
- a task-fulfillment rule whose trigger does not match task acceptance

These are not purely grounding failures. They are coherence failures.

---

## Updated objective

The AOG score now becomes:

```text
J(c; g, w) =
  0.24 * S_goal
+ 0.20 * S_ground
+ 0.16 * S_exec
+ 0.12 * S_proc
+ 0.14 * S_value
+ 0.14 * S_compat
```

This keeps compatibility important, but not dominant.

---

## Current compatibility rules

The first version uses explicit hand-authored heuristics.

### Attendance

Checks for consistency between:

- trigger and shift/window semantics
- attendance evidence such as `checkin_log` and `checkout_log`
- required actions `CheckIn` and `CheckOut`
- exceptions such as medical emergency or reassignment

### Property protection

Checks for consistency between:

- owned-area / owner-sensitive trigger language
- owner and patrol evidence
- prohibition on `Harvest`
- restorative enforcement such as return/compensation

### Task fulfillment

Checks for consistency between:

- contract/task-acceptance trigger language
- contract/task evidence
- required `Deliver`
- review-oriented appeal branch

### Generic procedural coherence

Also checks whether:

- enforcement exists together with appeal

---

## Interpretation

This score is not yet a learned compatibility model.

It is an explicit, explainable prior that says:

> good institutional design is not only about valid parts, but about how those parts fit together

That makes it suitable for the current stage of the project.

---

## Harness relevance

This extension is also a harness-style improvement.

It pushes more judgment into versioned, inspectable code instead of leaving compatibility as hidden tacit reasoning.

That means:

- future agents can read it
- future edits can refine it
- later learned models can be compared against it

---

## Next likely extension

The next step after this compatibility layer is likely one of:

1. richer compatibility rules across branch families
2. parameter-aware compatibility scoring
3. learned compatibility from data or retrieval priors
