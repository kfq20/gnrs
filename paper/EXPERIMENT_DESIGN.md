# Experiment Design v2 — Grounded Normative Rule Synthesis (GNRS)

**Target venue.** EMNLP 2026 Main, Long (8 pages content + unlimited refs + appendix).
**Owners.** Claude (writing/analysis lead) + codex (implementation lead) + user (author).
**Code root.** `paper/` (sibling of `src/`); imports `tongworld_charter` as a library.
**v1 vs v2.** v1 was systems-paper framing with weak baselines and scorer leakage. v2
reframes as a structured NLG task with strong baselines, independent evaluator, and
diagnostic analysis as the main contribution. See `CHANGELOG_v1_to_v2.md` for the change
rationale.

This document is the spec codex executes against. Every experiment, ablation, and metric
below is reproducible from a single config file plus a fixed seed list. Do not deviate
without checking with the author.

---

## 1. Task Definition: Grounded Normative Rule Synthesis (GNRS)

We define a new structured NLG task. **This task definition is the paper's primary
artifact**, alongside the analysis.

### 1.1 Task

Given:
- An **atomic management goal** `g` (a structured object specifying roles, scenes, required
  and forbidden actions, required evidence channels, and a value vector across fairness /
  order / efficiency / autonomy / safety).
- A **simulated world** `W` (typed primitives: roles, actions, observables, evidence
  channels, scenes).
- A **world projection** `P` (a concrete simulation snapshot — in our case AI-town, with
  286 actions, 3,285 resources, 38 rooms; the projection maps abstract primitives onto
  concrete simulated entities).

Produce a **natural-language charter clause** that:
1. **Goal-aligned**: covers `g`'s required and forbidden actions and observables.
2. **World-grounded**: every referenced action / role / scene / evidence channel exists in
   `W`.
3. **Simulation-grounded**: every referenced concrete entity (action, scene, object,
   evidence) appears in the projection `P`.
4. **Procedurally complete**: contains an exception, an enforcement, and an appeal branch.
5. **Value-aligned**: relative weights of constraints align with `g`'s preferred values.

The output is **prose**, not JSON. Internal representations (e.g., AOG) are model choices,
not part of the task definition.

### 1.2 Why this is an NLP task and not pure planning

- The output is natural language consumed by humans. Fluency, professional readability, and
  faithful expression of grounded constraints in prose are first-class quality dimensions.
- The constraints (grounding, procedural completeness) cannot be checked by symbolic
  matching alone — phrasing matters: a clause that *reads* as enforceable but references
  unsupported evidence channels is a failure case.
- The candidate-generation step is fundamentally a conditional generation problem — given
  a slot's structural role and the world primitives, produce a fluent NL fragment.

### 1.3 Relation to existing NLP tasks
- **Constrained / structured generation**: GNRS extends schema-guided generation with
  grounding to a typed world.
- **Grounded NLG / data-to-text**: GNRS adds normative-procedural structure (exception,
  enforcement, appeal) on top of grounding.
- **Legal / contract NLP**: most prior work parses; GNRS synthesizes.
- **LLM agents in simulators**: prior work uses simulators as behavior generators; GNRS
  uses them as *grounding sources* for rule synthesis — a novel framing.

---

## 2. Frozen Scientific Claim

> For Grounded Normative Rule Synthesis, **(C1)** structured-search generation with
> simulation-grounded candidates outperforms strong LLM workflows that match its compute
> budget; **(C2)** both grounding and search are individually necessary — removing either
> drops quality below the strongest LLM baseline; **(C3)** removing adaptive move-family
> scheduling, candidate `score_hint`, or hard constraints individually degrades quality;
> **(C4)** the dominant source of quality is candidate quality at the **TRIGGER and
> EVIDENCE** slots, not at PROCEDURE — a slot-wise sensitivity bottleneck that holds across
> goal categories, scene families, and a perturbed world seed.

C4 is the central diagnostic insight and the paper's punchline. C1–C3 establish that the
analysis is not on a strawman.

We additionally report:
- **(R1) Scorer-evaluator independence**: M wins by an *independent* rubric-based evaluator
  `s_eval`, by LLM-judge consensus, and by author blind eval — three separate evaluators.
  ρ(s_search, s_eval) and ρ(s_search, human) reported for transparency.
- **(R2) Generalization**: C1 and C4 hold (i) on a held-out scene family, and (ii) on a
  perturbed world seed.
- **(R3) Reference-based NLG metrics**: BLEURT-20 and BERTScore against 50 human-written
  references corroborate the rubric.

---

## 3. Notation, Data, Models

### 3.1 Models
- **Generator LLM (main).** `claude-sonnet-4-6`. `temperature=0.3`, `max_tokens=2048`.
- **Independent rubric evaluator LLM.** `claude-sonnet-4-6` with a *different* system prompt
  + rubric (defined in `BASELINES_AND_EVAL.md` v2 §6). The rubric scoring is `s_eval`.
- **LLM judges.** `claude-opus-4-7` and `gpt-4o-2024-11-20`, both at `temperature=0.0`.
- **Reverse parser** (for B1 only). `claude-sonnet-4-6`, JSON-tool-forced.

### 3.2 Data

**Goal library v2.** Extend `data/atomic_goal_library_v1.json` from 20 goals to **120
goals** across **8 scene families** and **3+1 categories** (3 existing + `mixed`).

| scene_family | goals | notes |
|---|---|---|
| service_coordination | 16 | check-in/out, shift handover |
| public_order_and_patrol | 16 | rule enforcement, patrol routes |
| commerce_and_exchange | 14 | trade, contracts, ownership |
| residence_and_rest | 14 | personal property, rest periods |
| labor_and_production | 14 | task delivery, quality control |
| education_and_play | 12 | shared resources, play areas |
| open_space_navigation | 12 | **held out as OOD** |
| crisis_response | 18 | emergency response, evacuation, harm prevention |

Goal categories: `attendance` 30 / `property` 30 / `task_execution` 30 / `mixed` 30.

**World seeds**: 2 variants.
- `world_v1`: original AI-town snapshot (286 actions, 3,285 resources, 38 rooms).
- `world_v1_perturbed`: drop 30% of rooms (random per seed = 17), drop 25% of resource
  families, swap 20% of canonical-action `direct_sources` to `inferred_sources`. Saved to
  `data/world_v1_perturbed.json`. **Used only for §7.2 robustness analysis.**

**Reference clauses**: 50 human-written gold NL clauses, one per random sample from the
test split (stratified across scene_family). **Drafting workflow**: Claude generates 1-2
candidate clauses per goal from the existing rule_based+world_derived seed templates, then
hand-rewrites each into coherent professional prose; author reviews in batches of 10 and
either approves, edits, or rejects (rejected goals get redrafted). Stored in
`data/references_v1.jsonl` with author signoff per entry.

### 3.3 Splits (locked by D2)
- **Dev**: 16 goals (2 per scene_family from non-OOD families). Used for prompt iteration
  and dev sanity checks. Numbers from dev are *not* reported.
- **Test**: 92 goals (the remaining non-OOD goals). All main numbers from this split.
- **OOD**: 12 goals from `open_space_navigation`. **Single hold-out** (per user decision —
  no 4-fold CV). Reported separately in §7.1.
- **Seeds**: `{17, 23, 42}` for all stochastic components.
- **Reference subset**: 50 of the 92 test goals have human references (random stratified).

### 3.4 Method M (full system)

```
Input: goal g, world W, projection P, seed s
1. bundle ← merge(RuleBasedGenerator(g),
                  WorldDerivedGenerator(g, W),
                  AiTownDerivedGenerator(g, P),
                  LLMAugmentedGenerator(g, W, P))
2. preferred ← argmax_{c ∈ bundle[slot]} c.score_hint  for each slot
3. A_0 ← AOGAssembler.assemble(g, bundle, preferred)
4. A* ← MCMC over AOG space:
       - 200 steps, temperature 0.08, seed s
       - operators: replace_slot / parameter_only / evidence_policy_swap /
                    coordinated_trigger_evidence
       - move-family weights adapted from current breakdown (aog_search.py:146)
       - search objective = s_search(A) := score_aog_with_ai_town(g, A, W, P)
       - Metropolis acceptance
5. NL_clause ← NLRenderer.render(A*)
6. return (A*, NL_clause)
```

`LLMAugmentedGenerator` is a new module (codex builds, see `BASELINES_AND_EVAL.md` v2 §4)
that prompts the LLM for 3 candidates per slot conditioned on goal + world summary +
projection summary, parses to `SlotCandidate`s with `source="llm_augmented"`, and applies a
grounding filter dropping payloads that don't overlap world/projection vocabularies.

### 3.5 Search scorer vs evaluation scorer (CRITICAL — anti-leakage)

| Symbol | Role | Used by |
|---|---|---|
| `s_search` | Search objective | Only inside `AOGSearch._score()` for M, B3, B5; only inside `B2-N` rerank |
| `s_eval` | **Headline evaluator** | All main-results tables; computed *after* search ends |
| `s_judge` | LLM-judge consensus | All main-results tables |
| `s_human` | Author blind eval | All main-results tables (subset of 100 pairs) |

`s_search` ≠ `s_eval` by design:
- `s_search` is the existing 7-component AOG score with 0.78/0.22 base/real-data weighting.
- `s_eval` is a **new rubric-based scorer** (codex builds `paper/eval/independent_scorer.py`)
  that scores the *NL clause* (not the AOG) on 5 rubric dimensions:
  1. **specificity** (concreteness of roles/actions/evidence)
  2. **executability** (could a real organization verify and enforce this)
  3. **linguistic fluency**
  4. **professional readability** (would this pass legal/HR review)
  5. **faithfulness** (clause reflects goal intent without distortion)

  Each dim is scored 1–5 by an independent LLM call with a rubric prompt; mean of 5 dims
  is `s_eval ∈ [1, 5]`. Crucially, fluency and professional-readability cannot be directly
  optimized by `s_search` — so improvements on `s_eval` cannot be explained by scorer-eval
  identity.

The paper reports **ρ(s_search, s_eval)** and **ρ(s_search, s_human)** explicitly. If
ρ ≈ 1, we are accidentally reporting the same metric twice and must redesign the rubric.

---

## 4. Methods Compared (9 conditions)

| Code | Method | Candidate gen | Search | Compute parity |
|---|---|---|---|---|
| B1 | Vanilla LLM (free text) | none | none | low |
| B2 | Schema-constrained LLM (single shot) | none | none | low |
| **B2-N** | Schema + best-of-N=8 rerank by `s_search` | none | none (rerank only) | matches M's LLM-call cost |
| **B2-R** | Schema + 2 rounds self-refine, rubric in prompt | none | none | matches M's LLM-call cost |
| **B2-G** | Schema + grounding prompt (world primitives + AI-town summary) | none | none | low–medium |
| B3 | Ours w/o grounding | rule + world + LLM-aug | MCMC | matches M |
| B4 | Ours w/o search (greedy assemble) | rule + world + AI-town + LLM-aug | none | matches M's gen cost |
| B5 | Ours w/o LLM candidates | rule + world + AI-town only | MCMC | low |
| **M** | **Full system** | rule + world + AI-town + LLM-aug | MCMC | reference |

**B2-N detail.** LLM produces 8 schema-constrained outputs (with different sampling seeds);
each output is converted to AOG and scored with `s_search`; the highest-scoring output is
returned. This is a strong rerank baseline that *uses the same scorer M's search uses* —
controlling for "M just optimizes the scorer harder."

**B2-R detail.** Round 1: schema generation. Round 2: critique prompt that gives the LLM
the rubric (the same one used for `s_eval`) and asks it to revise. Round 3 (optional, only
if cost permits): final polish. This is the strongest "LLM workflow" baseline.

**B2-G detail.** Prompt augmented with a structured summary of `W` primitives and `P`
projection. No search, no AOG decomposition. Tests whether grounding can be achieved by
prompting alone.

**B5 detail.** Strips the LLM-augmented generator. Tests "is the LLM-aug generator's
contribution non-trivial, or are rule+world+AI-town candidates already enough?"

---

## 5. Main Experiment (§6 in paper)

### 5.1 Grid

9 methods × 92 test goals × 3 seeds = **2,484 main runs**. Each run produces:
- AOG (where applicable)
- NL clause
- All 7 components of `s_search`, plus `s_search.total`
- All 5 dimensions of `s_eval`, plus `s_eval.mean`
- BLEURT-20 and BERTScore (only on the 50 reference subset)
- Wall-clock, tokens, cost

### 5.2 Headline metrics
- **Primary**: `s_eval.mean` over (test_goals × 3 seeds), mean ± 95% bootstrap CI.
- **Secondary**: hard-constraint satisfaction rate (binary; goal-alignment ≥ 0.99 ∧
  world-grounding ≥ 0.6 ∧ exec ≥ 0.6 ∧ real-data ≥ 0.5).
- **Reference-based**: BLEURT-20, BERTScore on the 50-reference subset.
- **Sanity (appendix)**: `s_search.total`, with explicit caveat that M was optimized
  against this.

### 5.3 Statistical tests
Paired bootstrap (1000 resamples) at the (goal, seed) level for each B vs M on `s_eval.mean`.
Bonferroni-corrected p-values across 8 comparisons. Significance threshold p < 0.01
post-correction. Report Cohen's d_z effect size alongside p.

### 5.4 What M needs to demonstrate
- M > B2-R (the strongest LLM baseline) on `s_eval` with p < 0.01 corrected.
- M > B3 and M > B4 (grounding + search both necessary).
- B5 ≤ M (LLM-aug generator helps; if not, we report this as a finding, not a failure).

---

## 6. Ablation Study (§7.1 in paper)

All ablations modify M only. Run on test split, 3 seeds.

| Code | Modification | What it tests |
|---|---|---|
| A1 | Uniform move-family weights ∧ no coordinated move (merged) | adaptive search machinery as a whole |
| A2 | Random candidate selection (ignore `score_hint`) | candidate ranking signal |
| A3 | No hard-constraint penalty | hard constraints |
| A4 | Search steps ∈ {100, 200} (no full sweep — see CHANGELOG) | step efficiency |
| A6 | AND-only evidence policy (no OR swap) | evidence-policy flexibility |

**Implementation.** `paper/run_search.py` accepts CLI flags
`--ablate-uniform-and-no-coord`, `--ablate-random-candidates`, `--ablate-no-hard-penalty`,
`--steps {100,200}`, `--ablate-and-only`. Subclass `AOGSearch` rather than modify `src/`.

---

## 7. Slot-wise Sensitivity Analysis (§7.2 — paper's central insight)

This is the chapter that turns a "system + analysis" paper into "diagnostic insight" paper.
**Do not skip; do not shrink.**

### 7.1 Protocol

For each slot type `s ∈ {SCOPE, TRIGGER, NORM_BODY, EVIDENCE_POLICY, PROCEDURE}` (5
conditions):
1. Run M normally. Record baseline `s_eval.mean` and per-component breakdown per goal.
2. **Degrade slot s.** Replace all candidates for slot `s` with random distractors sampled
   from a pool of *real* candidates from other goals (built once over the whole library).
   Distractor count matched to original count per slot.
3. Re-run M with degraded bundle. Record degraded `s_eval.mean`.

5 slots × 92 test goals × 3 seeds = **1,380 sensitivity runs**.

### 7.2 Reported quantities
- **Δ table.** Mean Δ`s_eval.mean` per (slot, goal_category) cell. With 95% CI.
- **Heatmap (Figure 5).** slot × scene_family Δ.
- **Mechanism decomposition.** Which `s_eval` rubric dimension absorbs the loss when each
  slot is degraded? E.g., degrading EVIDENCE may primarily hurt *executability*; degrading
  PROCEDURE may primarily hurt *faithfulness*. Report breakdown.
- **Δ across world seeds.** Repeat the protocol on `world_v1_perturbed` (subset: 5 slots ×
  30 sampled test goals × 1 seed = 150 runs). Show that the slot ranking is preserved.

### 7.3 Pre-registered hypothesis (state in §3 method, evaluate in §7)

> **H_sens**: TRIGGER and EVIDENCE_POLICY degradations cause Δ`s_eval.mean` ≥ 0.30 (on the
> 1–5 rubric scale) on average; PROCEDURE degradation causes Δ`s_eval.mean` ≤ 0.10. The
> ordering Δ_TRIGGER > Δ_EVIDENCE > Δ_NORM_BODY > Δ_SCOPE > Δ_PROCEDURE holds in at least
> 6 of 7 non-OOD scene families.

If H_sens fails, we publish the alternative finding honestly. We do not silently rephrase
toward whatever the data says.

---

## 8. Generalization (§7.3 in paper)

### 8.1 Held-out scene family (OOD)
12 goals from `open_space_navigation`, never used for prompt or hyperparameter tuning. All
9 methods evaluated. Single hold-out only (per user decision); we frame this as a
limitation in §9 of the paper.

### 8.2 World perturbation
Re-run M, B2-R, B5 on `world_v1_perturbed` for 30 test goals × 3 seeds = 270 runs. Report
absolute `s_eval` and Δ vs world_v1. Tests whether grounding gains are robust to world
churn. Also re-run sensitivity (§7.2) on the perturbed world (150 runs above).

### 8.3 What is NOT in this paper
- Cross-generator-LLM (GPT-4o re-runs of M+B2-R) — cut for time, deferred.
- Cross-domain (game rules, statutes, code-of-conduct) — cut for time, deferred.

Both deferrals stated in §9 limitations.

---

## 9. Independent Evaluation (§8 in paper)

### 9.1 LLM-judge eval (300 pairs)
Sample 300 (goal, NL_clause) pairs uniformly stratified across the 9 methods (33-34
each, M oversampled by 1).
- Each pair scored by **Claude Opus 4.7** and **GPT-4o** independently.
- Rubric: same 5 dimensions as `s_eval` (re-used to control for evaluator design effort,
  but with judges *independent* from the scoring model).
- Methods are **blinded**: pair JSONs strip method tags before judging.
- Inter-judge κ on overall (Likert binarized at ≥4) reported. Report consensus = mean.

### 9.2 Author blind eval (100 pairs, **runs before LLM-judge**)
- 100 pairs sampled stratified across methods (~11 per method).
- Author scores blind on 4 dimensions (specificity, executability, faithfulness, overall),
  ≤ 90 sec per pair.
- 50 pairs Day 9, 50 pairs Day 10. Author hands results to Claude before judges run on D11.
- Compute: κ(author, Opus), κ(author, GPT-4o), Spearman ρ between author overall and
  consensus, Spearman ρ between author overall and `s_eval.mean`.

### 9.3 Acceptance thresholds

| Metric | Acceptable | If below |
|---|---|---|
| κ(author, judge consensus) on overall | ≥ 0.40 | Headline metric becomes author + s_eval; LLM-judge is supplementary |
| κ(Opus, GPT-4o) on overall | ≥ 0.50 | Disclose disagreement transparently |
| ρ(s_search, s_eval) | ≤ 0.85 | Rubric needs redesign to be more independent |
| ρ(s_search, s_human) | ≤ 0.90 | Same |

If ρ(s_search, s_eval) > 0.85, the rubric is too aligned with the search scorer and the
independence claim is weak. We will redesign the rubric (cost: ~0.5 day).

### 9.4 Three-evaluator main table

Headline results table reports three independent evaluator columns per method:

| Method | s_eval.mean | s_judge consensus | s_human (subset) | hard_ok % | BLEURT-20 |
|---|---|---|---|---|---|

**M wins only if M beats baselines on all three evaluators with p < 0.01 corrected.** If M
wins on `s_eval` but not on `s_human`, we lead with the discrepancy, not the win.

---

## 10. Qualitative Analysis (§8.5 in paper)

Mandatory ~0.5 page. Reviewers want to *see* language quality.

- 5 paired NL clauses (B2 vs M for the same goal), one per scene_family.
- Annotation: highlight ungrounded payloads in B2 (red), grounded payloads in M (green),
  show missing procedure branches in B2.
- Show 1 failure case where M underperforms B2 — honest balance.

Source: hand-pick from the main run JSONs. Author and Claude jointly select examples after
the §6 numbers are in.

---

## 11. Pseudocode

### 11.1 Per-run pipeline
```python
def run_one(method, goal, seed, world, projection, ref_subset):
    if method == "B1":
        text = llm_freeform(goal, model, seed)
        aog  = reverse_parse(text, goal)
    elif method == "B2":
        aog_dict = llm_schema(goal, slot_schema, model, seed)
        aog = build_from_dict(aog_dict, goal); text = render_nl(aog)
    elif method == "B2-N":
        candidates = [llm_schema(goal, slot_schema, model, seed=seed*100+i) for i in range(8)]
        aogs = [build_from_dict(c, goal) for c in candidates]
        scores = [s_search(g, a, world, projection) for a in aogs]
        aog = aogs[argmax(scores)]; text = render_nl(aog)
    elif method == "B2-R":
        aog_dict = llm_schema(goal, slot_schema, model, seed)
        text_v1 = render_nl_from_dict(aog_dict)
        critique = llm_critique(text_v1, goal, rubric=eval_rubric)
        aog_dict = llm_revise(aog_dict, critique, goal)
        text = render_nl_from_dict(aog_dict); aog = build_from_dict(aog_dict, goal)
    elif method == "B2-G":
        prompt = inject_world_summary(goal, world, projection)
        aog_dict = llm_schema(goal, slot_schema, model, seed, prompt_override=prompt)
        aog = build_from_dict(aog_dict, goal); text = render_nl(aog)
    elif method == "B3":
        bundle = candidates(goal, world, include_ai_town=False, with_llm=True)
        aog = search(bundle, goal, world, scorer=score_aog,
                     adaptive=True, steps=200, seed=seed); text = render_nl(aog)
    elif method == "B4":
        bundle = candidates(goal, world, include_ai_town=True, with_llm=True)
        aog = greedy_assemble(bundle, scorer=score_aog_with_ai_town); text = render_nl(aog)
    elif method == "B5":
        bundle = candidates(goal, world, include_ai_town=True, with_llm=False)
        aog = search(bundle, goal, world, scorer=score_aog_with_ai_town,
                     adaptive=True, steps=200, seed=seed); text = render_nl(aog)
    elif method == "M":
        bundle = candidates(goal, world, include_ai_town=True, with_llm=True)
        aog = search(bundle, goal, world, scorer=score_aog_with_ai_town,
                     adaptive=True, steps=200, seed=seed); text = render_nl(aog)

    s_search_breakdown = score_aog_with_ai_town(goal, aog, world, projection)
    s_eval_breakdown   = independent_rubric_eval(goal, text)        # NEW
    bleurt_score       = bleurt(text, ref_subset[goal.id]) if goal.id in ref_subset else None
    bertscore          = bertscore(text, ref_subset[goal.id]) if goal.id in ref_subset else None
    return aog, text, s_search_breakdown, s_eval_breakdown, bleurt_score, bertscore
```

### 11.2 Sensitivity (§7)
```python
def sensitivity_run(slot_to_degrade, goal, seed, world, projection, distractor_pool):
    bundle = candidates(goal, world, include_ai_town=True, with_llm=True)
    bundle = degrade_slot(bundle, slot_to_degrade, distractor_pool, rng=seed)
    aog = search(bundle, goal, world, scorer=score_aog_with_ai_town,
                 adaptive=True, steps=200, seed=seed)
    text = render_nl(aog)
    return s_eval = independent_rubric_eval(goal, text)
```

---

## 12. Compute & Cost

### 12.1 Run-count summary

| Group | Runs | LLM calls/run (gen) | Notes |
|---|---|---|---|
| §5 main: 9 methods × 92 goals × 3 seeds | 2,484 | varies (B1=2, B2=1, B2-N=8, B2-R=3, B2-G=1, B3=1, B4=1, B5=0, M=1) | Heaviest is B2-N |
| §5 reference subset (for BLEURT/BERT): 9 methods × 50 goals × 3 seeds | (subset of above) | — | Just adds compute, no new gen |
| §6 ablations: 5 ablations × 92 × 3 | 1,380 | 1 each | M-variant LLM-aug call only |
| §7.2 sensitivity: 5 slots × 92 × 3 | 1,380 | 1 each | M-variant LLM-aug call only |
| §7.2 sensitivity perturbed world: 5 × 30 × 1 | 150 | 1 each | |
| §8.1 OOD: 9 methods × 12 OOD × 3 | 324 | varies | |
| §8.2 perturbed world: 3 methods × 30 × 3 | 270 | varies | |
| §9.1 LLM judge: 300 pairs × 2 judges | 600 | 1 each | Eval calls, ~800 out tok |
| Independent rubric eval: scoring all NL clauses | 5,988 (= sum of all gen runs needing s_eval) | 1 each | Eval calls, ~600 out tok |
| **Total LLM calls** | ~14,000 |  |  |

### 12.2 Token cost estimate (50% buffer applied at end)

Sonnet 4.6: $3/M input, $15/M output. Opus 4.7: $15/M input, $75/M output. GPT-4o:
$2.5/M input, $10/M output.

| Bucket | Sonnet in (M) | Sonnet out (M) | Opus in (M) | Opus out (M) | GPT-4o in (M) | GPT-4o out (M) | Cost |
|---|---|---|---|---|---|---|---|
| §5 main generation (LLM-aug + B*-* gen calls; ~6,500 calls × ~3K in × ~1.5K out) | 19.5 | 9.8 | — | — | — | — | $205 |
| §6 + §7 + §8 generation (~3,500 calls × similar) | 10.5 | 5.3 | — | — | — | — | $110 |
| Independent rubric eval (~6,000 calls × 2.5K in × 0.6K out) | 15.0 | 3.6 | — | — | — | — | $99 |
| LLM-judge Opus (300 calls × 3.5K × 0.8K) | — | — | 1.05 | 0.24 | — | — | $34 |
| LLM-judge GPT-4o (300 calls × 3.5K × 0.8K) | — | — | — | — | 1.05 | 0.24 | $5 |
| Reference drafting (50 × 4K × 1.5K + 50 × 2K × 1K) | 0.3 | 0.13 | — | — | — | — | $3 |
| **Subtotal** | | | | | | | **~$456** |

That's already over budget. Cost-trimming actions baked into v2:
- B2-N: reduce N from 8 → **6** if mid-experiment cost projection trends high. Saves ~$25.
- Independent rubric eval: batch 5 dimensions in one prompt (single call returns all 5
  scores) — already assumed above. Cannot trim further.
- Cut reference subset of methods that don't get reported on BLEURT (only need M, B2-R,
  B2-G, B5 vs references = 4 methods × 50 × 3 = 600 references compared) — eliminates
  unnecessary BLEURT calls for B1/B2-N/B3/B4. Saves ~$15.
- Skip B2-N on the 30 perturbed-world goals (only need M, B2-R, B5 there).

**Adjusted budget estimate: ~$400.** Hard cap remains $400 absolute. If §5 main alone
projects to exceed $250, codex flags author and we drop B2-N to N=4.

### 12.3 Cost monitoring

`paper/utils/cost_tracker.py` (codex builds D2) writes every LLM call to
`paper/runs/cost.sqlite`. `paper/utils/cost_report.py` runs daily; if cumulative > $200,
codex flags author. If > $350, **stop** and re-plan.

---

## 13. Risks & Mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| Reverse-parser unreliable for B1 | High | Validate on 5 dev goals; if recall < 80% on any slot, drop B1 entirely (we have 8 other baselines). Acknowledge in paper. |
| LLM-aug generator hallucinates ungrounded payloads | Medium | Grounding filter (drop payloads with no overlap with W∪P vocab). Log filter rate per run; if median > 50%, escalate. |
| Cost overrun | High | Reduce B2-N=8 → 6 → 4 in successive trims. Cost tracker daily report. Hard cap $400. |
| Independent rubric not actually independent (ρ(s_search, s_eval) > 0.85) | Medium | Pre-validate on dev: compute ρ on 16 dev goals × 3 methods. If too high, redesign rubric on D2 (cost: 0.5 day). |
| Author eval not done in time | Medium | 100 pairs in 2 days = 50/day = ~75 min/day. Schedule explicit blocks D9/D10. |
| Reference clauses delayed | Medium | Claude drafts D2 morning, user reviews D2 evening + D3 morning in batches of 10. Drop to 25 references if needed. |
| Step count = 200 insufficient | Low | A4 ablation tests 100 vs 200; if 200 isn't a saturation point, escalate to 300 (small cost). |
| LLM-judge κ < 0.40 with author | Medium | Lead with author + s_eval in main table; LLM-judge supplementary. Disclose. |
| Scope creep | High | Frozen contract is this doc + CHANGELOG. New experiments need explicit author signoff. Each one ≥ 1 day. |
| `crisis_response` goal-family construction takes longer than expected | Medium | Codex drafts 18 goals from existing library by perturbation; user reviews. If drafting is slow, drop family to 12 goals (total goals become 114). |
| Goal-library extension introduces schema bugs | Medium | Run `tests/test_atomic_goal_library.py` after every batch of 10. Failing goals are dropped, not patched. |

---

## 14. Timeline (14 days, EMNLP submission)

| Day | Deliverable | Owner |
|---|---|---|
| D1 (today) | v2 design docs (this) + CHANGELOG | Claude (done) |
| D2 | Goal library extension to 120; LLMAugmentedGenerator; reverse parser; LLM client + cost tracker; reference drafts batch 1 (25) | codex + Claude (refs) |
| D3 | All 9 baselines runnable end-to-end on 1 dev goal; reference drafts batch 2 (25); user reviews refs | codex + user |
| D4 | Independent rubric scorer impl + dev validation (ρ check); main grid §5 starts | codex |
| D5 | Main grid §5 complete + first table draft | codex → Claude |
| D6 | Ablations §6 + sensitivity §7.1–7.2 grid | codex |
| D7 | OOD §8.1 + perturbed-world §8.2 + sensitivity perturbed grid | codex |
| D8 | Author starts blind eval (50 pairs); methods + experiments draft | user + Claude |
| D9 | Author finishes blind eval (50 pairs); LLM judge runs | user + codex |
| D10 | Judge agreement analysis; qualitative case selection | Claude + user |
| D11 | Method + experiments + analysis sections drafted | Claude |
| D12 | Intro + related work + discussion + limitations | Claude |
| D13 | Figures (heatmap, paired-clause comparison, system diagram), tables polish | Claude + user |
| D14 | Final read-through, formatting, EMNLP submission | user |

---

## 15. Definition of Done

A run is "done" when:
- ✅ All 9 main-experiment cells filled, 3 seeds each (2,484 runs)
- ✅ A1–A4, A6 ablations complete for M
- ✅ Sensitivity 5×92×3 + 5×30×1 perturbed grid complete (1,530 runs)
- ✅ §8.1 OOD + §8.2 perturbed-world grids complete (594 runs)
- ✅ Independent rubric eval scored on every gen run
- ✅ 300-pair LLM judge complete with κ between Opus and GPT-4o reported
- ✅ 100-pair author blind eval complete with κ vs each judge reported
- ✅ ρ(s_search, s_eval), ρ(s_search, s_human) reported
- ✅ Cost tracker SQLite committed; total cost ≤ $400
- ✅ All numbers reproduce from `paper/run_all.py` on a fresh checkout

The paper is "done" when:
- ✅ 8 pages exactly (EMNLP long format)
- ✅ Each of C1–C4, R1–R3 backed by an explicit table or plot
- ✅ Qualitative case studies (5 paired clauses) included as Figure 1 + §8.5
- ✅ Limitations honestly acknowledge: single-generator LLM, single OOD hold-out, simulator
     dependence, English-only
- ✅ Reproducibility appendix points to `paper/configs/main.yaml` and seed list
