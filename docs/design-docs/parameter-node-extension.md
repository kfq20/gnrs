# Parameter Node Extension

## Purpose

This extension introduces explicit parameter choices into the charter AOG pipeline.

Parameters capture operational details that are too specific to encode as branch families alone, such as:

- trigger window length
- appeal window length
- repeat violation threshold
- owner claim review horizon
- delivery deadline horizon

---

## Why parameters matter

A clause is not fully specified by structure alone.

For example, these are different rules even if the branch structure is the same:

- check in within 5 minutes vs 15 minutes
- appeal within 24 hours vs 48 hours
- escalate after 2 violations vs 3 violations

Adding parameter nodes makes the project more realistic and more mathematically interesting.

---

## Current implementation

### Data layer

`data/seed_templates.json` now includes `parameters` blocks for each goal family.

### Candidate layer

`candidate_generators.py` now generates parameter candidates and assigns them to slot types such as:

- `trigger_parameter`
- `enforcement_parameter`
- `appeal_parameter`

### Assembly layer

`aog_assembly.py` now:

- selects parameter candidates
- instantiates parameter terminal nodes
- stores selected parameter values in `CharterAOG.parameters`

### Search layer

`aog_search.py` now allows parameter slots to be searched like other slots.

### Scoring layer

`aog_scoring.py` now includes parameter-aware compatibility checks.

---

## Conceptual view

The clause is now:

```text
c = (V, E, theta, v_c)
```

where `theta` is no longer just implicit. It is partially realized through explicit parameter nodes and `graph.parameters`.

---

## Current limitation

This is still a discrete-parameter baseline.

The project does not yet support:

- continuous threshold optimization
- learned parameter policies
- deeper parameter-branch coupling

But it is already enough to make the AOG more operational and to let search optimize over rule details rather than only over structural families.
