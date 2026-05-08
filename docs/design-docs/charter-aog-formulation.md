# Charter AOG Formulation

## Goal

This document defines the canonical And-Or Graph style representation for the TongWorld charter task:

```text
AtomicGoal -> Charter AOG -> Structured Clause -> Charter Text
```

The purpose of the AOG is to make charter generation a structured search problem rather than a direct text generation problem.

---

## 1. Problem formulation

We keep the task scope deliberately bounded.

Input:

```text
g = (id, category, intent, org, scenes, roles, objects, v_g)
```

where:

- `id`: goal identifier
- `category`: goal family such as attendance, property, task fulfillment
- `intent`: governance intent
- `org`: organization type
- `scenes`: applicable scene set
- `roles`: applicable role set
- `objects`: governed object set
- `v_g`: goal value vector

TongWorld world model:

```text
w = (R, A, O, E, S)
```

where:

- `R`: role vocabulary
- `A`: action primitive vocabulary
- `O`: observable vocabulary
- `E`: evidence channel vocabulary
- `S`: scene vocabulary

Target:

```text
c* = argmax_c J(c; g, w, z)
```

where `c` is a charter AOG, and `z` denotes optional retrieved priors or templates.

---

## 2. Why AOG for charters

A charter clause has both:

- mandatory components that must coexist
- alternative branches where one of several institutional choices is selected

This makes the problem naturally compatible with And-Or Graphs.

### `And` structure is useful for

- scope + trigger + norm body + evidence + procedure
- role set + scene set + object set
- exception + enforcement + appeal as a procedural bundle

### `Or` structure is useful for

- obligation vs prohibition vs mixed norm
- one evidence strategy vs another
- different exception families
- different sanction ladders
- different appeal routes

Thus, a charter is not one flat record. It is a structured compositional object.

---

## 3. Canonical charter AOG

### 3.1 Root form

The charter AOG is:

```text
c = (V, E, theta, v_c)
```

where:

- `V`: nodes
- `E`: edges
- `theta`: parameter assignments for selected branches
- `v_c`: clause value vector

### 3.2 Root expansion

The top-level clause expands as:

```text
ClauseRoot
  -> AND(
       Scope,
       Trigger,
       NormBody,
       EvidencePolicy,
       Procedure
     )
```

This means a complete clause must specify all five parts.

### 3.3 Scope subgraph

```text
Scope
  -> AND(RoleSet, SceneSet, ObjectSet?)
```

where `ObjectSet` may be optional for some categories.

### 3.4 Trigger subgraph

```text
Trigger
  -> OR(
       EventTrigger,
       TimeTrigger,
       StateTrigger,
       MixedTrigger
     )
```

Examples:

- `scheduled shift begins`
- `member accepts a contract`
- `fatigue exceeds threshold`
- `member enters protected area during patrol window`

### 3.5 Norm body subgraph

```text
NormBody
  -> OR(
       Obligation,
       Prohibition,
       MixedNorm
     )
```

and:

```text
MixedNorm
  -> AND(RequiredActionSet, ForbiddenActionSet)
```

This gives a direct place for the rule to choose its normative family.

### 3.6 Evidence policy subgraph

```text
EvidencePolicy
  -> OR(
       SingleEvidence,
       MultiEvidenceAND,
       MultiEvidenceOR,
       HybridEvidence
     )
```

This is important because institutional rules differ in how much evidence they demand.

### 3.7 Procedure subgraph

```text
Procedure
  -> AND(
       ExceptionBranch,
       EnforcementBranch,
       AppealBranch
     )
```

with internal alternatives:

```text
ExceptionBranch
  -> OR(ExceptionSet, NoException)

EnforcementBranch
  -> OR(
       WarningOnly,
       TieredSanction,
       RestorativeThenSanction,
       AutomaticRestriction
     )

AppealBranch
  -> OR(
       ManagerReview,
       CommitteeReview,
       PatrolReview,
       NoAppeal
     )
```

Whether `NoException` or `NoAppeal` is legal is not decided by the graph alone. It is decided by constraints and score functions.

---

## 4. Node taxonomy

The current recommended node taxonomy is below.

### Structural nodes

- `ClauseRoot`
- `AndNode`
- `OrNode`

### Semantic slot nodes

- `ScopeNode`
- `TriggerNode`
- `NormNode`
- `EvidencePolicyNode`
- `ProcedureNode`

### Terminal / content nodes

- `RoleSetNode`
- `SceneSetNode`
- `ObjectSetNode`
- `ActionNode`
- `EvidenceAtomNode`
- `ExceptionNode`
- `EnforcementNode`
- `AppealNode`
- `ParameterNode`
- `TextAtomNode`

### Specialized branch labels

- `ObligationNode`
- `ProhibitionNode`
- `MixedNormNode`
- `EventTriggerNode`
- `TimeTriggerNode`
- `StateTriggerNode`
- `SingleEvidenceNode`
- `MultiEvidenceANDNode`
- `MultiEvidenceORNode`
- `TieredSanctionNode`
- `RestorativeSanctionNode`
- `ManagerReviewNode`
- `CommitteeReviewNode`

---

## 5. Edge semantics

We separate graph edges from branch selection decisions.

### 5.1 Expansion edges

The graph itself uses edges such as:

- `expands_to`
- `contains`
- `binds_parameter`
- `references_world_symbol`

### 5.2 Selection semantics

For `OrNode`, only one branch or one subset of branches may be selected, depending on the node's policy.

We define:

```text
sigma(n) = selected child configuration of node n
```

Examples:

- `NormBody` selects exactly one of `Obligation`, `Prohibition`, `MixedNorm`
- `ExceptionBranch` may select multiple exception terminals if configured as a set-valued OR group

Thus some OR nodes are:

- `exclusive-or`
- `set-or`

This distinction should be explicit in code.

---

## 6. Parameters and thresholds

The AOG alone is not enough. We need parameters.

Examples:

- check-in time window
- deadline threshold
- fatigue threshold
- repeat violation threshold
- appeal window

Therefore:

```text
theta = {theta_1, theta_2, ..., theta_k}
```

and parameters are attached via `ParameterNode`.

Examples:

```text
TimeTrigger -> ParameterNode(window = 10 minutes)
TieredSanction -> ParameterNode(repeat_threshold = 2)
AppealBranch -> ParameterNode(appeal_window = 24 hours)
```

---

## 7. Value layer

Each goal carries a value vector:

```text
v_g in R^d
```

In the current MVP:

```text
d = 5
v = [order, fairness, efficiency, autonomy, safety]
```

Each clause candidate also has a value vector:

```text
v_c in R^d
```

The graph should support value attachment at either:

- root level: one value vector for the whole clause
- branch level: local value tendencies on enforcement/appeal/exception subgraphs

Future scoring can then use:

```text
S_value(c, g) = sim(v_c, v_g)
```

A later extension is to make different subgraphs contribute to different value dimensions.

---

## 8. Constraints over the AOG

The graph defines candidate structure. Constraints decide whether it is legal.

### 8.1 Structural constraints

Examples:

```text
Complete(c) = 1 if Scope, Trigger, NormBody, EvidencePolicy, Procedure all exist
```

### 8.2 World grounding constraints

Examples:

```text
GroundedAction(c, w) = 1 if all referenced actions are in A
GroundedEvidence(c, w) = 1 if all referenced evidence items are in E or O
GroundedRole(c, w) = 1 if all roles are in R
```

### 8.3 Procedural constraints

Examples:

```text
Punitive(c) => HasAppeal(c)
HighRisk(c) => HasException(c)
```

### 8.4 Goal coverage constraints

Examples:

```text
Coverage(c, g) = 1 if required/forbidden actions implied by g are represented in NormBody(c)
```

---

## 9. Search problem on the AOG

The charter task becomes search over graph structures and parameters.

### 9.1 Search state

A search state is a partially or fully instantiated charter AOG:

```text
x_t = (c_t, theta_t)
```

### 9.2 Local operators

Examples of operators:

- add/remove role in `RoleSet`
- switch trigger family
- add evidence atom
- replace `WarningOnly` with `TieredSanction`
- add exception branch
- change parameter thresholds
- switch appeal route
- adjust value vector

### 9.3 Objective

```text
J(c; g, w, z) =
  alpha_1 * S_goal
+ alpha_2 * S_ground
+ alpha_3 * S_exec
+ alpha_4 * S_proc
+ alpha_5 * S_value
+ alpha_6 * S_prior
```

where `S_prior` is optional similarity to retrieved priors or templates.

### 9.4 MCMC-style update

```text
c' ~ q(c' | c)
```

Accept with:

```text
P(accept) = min(1, exp((J(c') - J(c)) / T))
```

This is the preferred baseline search view for the project.

---

## 10. Where LLMs and datasets enter

The AOG is the canonical target representation.

External sources should not bypass it.

### 10.1 Candidate generation sources

We should support several candidate sources:

1. `Rule-based generator`
   - grammar and hand-authored institutional skeletons
2. `World-derived generator`
   - candidates derived from TongWorld actions, observables, and evidence
3. `Retrieved template generator`
   - candidates derived from external normative or charter-like corpora
4. `LLM generator`
   - propose trigger/exception/enforcement/appeal subgraphs or fill missing slots

### 10.2 Proper role of LLMs

LLMs should be used to:

- suggest subgraph candidates
- parse fuzzy goal text into structured slots
- render final charter prose

LLMs should **not** be the final decision-maker for the clause.

Final selection should remain with:

- AOG constraints
- world grounding
- explicit scoring
- structured search

---

## 11. Immediate implementation target

The next implementation target should be:

1. replace the current flat `ClauseGraph` notion with a real AOG skeleton
2. define `AndNode`, `OrNode`, and `TerminalNode`
3. represent the five top-level slots explicitly
4. prepare for candidate generators to produce subgraphs instead of plain strings

This should happen before large-scale LLM or dataset integration.

---

## 12. One-sentence summary

> A TongWorld charter clause should be formulated as a compositional And-Or Graph whose root expands into scope, trigger, norm body, evidence policy, and procedure, with explicit parameters, value vector, world grounding constraints, and search operators defined over the graph.
