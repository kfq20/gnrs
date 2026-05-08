# Experiment Design — Grounded Structured Search for Normative Rule Synthesis

**Target venue.** EMNLP 2026 Main, Long (8 pages).
**Author owner.** Claude (writing/analysis lead) + codex (implementation lead).
**Code root.** `paper/` (sibling of `src/`); imports `tongworld_charter` as a library.

This document is the spec codex executes against. Every experiment, ablation, and metric below
must be reproducible from a single config file plus a fixed seed list. Do not deviate without
checking with the author.

---

## 1. Scientific Claim (frozen)

> For *normative rule synthesis* — generating organizational charter clauses that must be (a)
> aligned with an atomic management goal, (b) grounded to a concrete simulated world, and (c)
> procedurally complete — a **structured-search pipeline over an And-Or-Graph (AOG) template
> with simulation-grounded scoring** outperforms free-form and schema-constrained LLM
> generation, and the dominant source of quality is **candidate quality at the TRIGGER and
> EVIDENCE slots**, not at PROCEDURE. Both the grounding signal and the search procedure are
> necessary; removing either drops quality below the schema-constrained LLM baseline.

This claim implies four falsifiable sub-claims that map 1:1 to the experiments below:

| # | Sub-claim | Experiment |
|---|---|---|
| C1 | Full method > all baselines on aggregate score | §3 Main |
| C2 | Both grounding and search are necessary | §3 Main rows B3, B4 |
| C3 | Removing adaptive move-family scheduling, candidate score_hint, or hard constraints individually degrades quality | §4 Ablation |
| C4 | TRIGGER/EVIDENCE candidate quality dominates final score; PROCEDURE is near-flat | §5 Sensitivity |

We additionally report a generalization study (§6) showing C1 holds across 7 scene families
and 3 goal categories, plus an LLM-judge study (§7) showing the automatic score correlates
with judged quality.

---

## 2. Notation, Data, Models

### 2.1 Inputs and outputs
- **Goal** `g`: an `AtomicGoal` from `data/atomic_goal_library_v2.json` (we extend the
  existing v1 from 20 → 50 goals; see §2.3).
- **World** `W`: `TongWorldModel` loaded from `data/world_model_seed.json`.
- **Projection** `P`: `data/ai_town_projection_v1.json` (used only when grounding is on).
- **Output** `A`: a `CharterAOG` with the canonical 5-slot topology
  (SCOPE/TRIGGER/NORM_BODY/EVIDENCE_POLICY/PROCEDURE).
- **Score** `s(A) ∈ [0, 1]`: weighted total from `aog_scoring.py`. See §2.6.

### 2.2 Models
- **Generator LLM (main).** `claude-sonnet-4-6` via Anthropic API. `temperature=0.3`,
  `max_tokens=2048`, top_p default. Used for B1, B2, and the LLM-augmented candidate
  generator in M (§2.5).
- **Generator LLM (cross-validation).** `gpt-4o-2024-11-20` via OpenAI API. Same hyper-params.
  Run only on §6.2 cross-model generalization slice (10 goals × 3 seeds).
- **Judge LLM.** `claude-opus-4-7` and `gpt-4o-2024-11-20` independently; report mean and
  Cohen's κ between judges as inter-rater agreement.

### 2.3 Goal library extension (D2 deliverable)
The current `atomic_goal_library_v1.json` has ~20 goals. We extend to **50 goals** with the
same schema (validated by `tests/test_atomic_goal_library.py`). Distribution target:

| scene_family | goals |
|---|---|
| service_coordination | 8 |
| public_order_and_patrol | 8 |
| commerce_and_exchange | 7 |
| residence_and_rest | 7 |
| labor_and_production | 7 |
| education_and_play | 6 |
| open_space_navigation | 7 |

Goal categories: `attendance` (15), `property` (15), `task_execution` (15), `mixed` (5).

**Extension procedure (codex).** For each scene_family, pick 1–2 existing goals as templates,
permute roles/scenes/objects from `world_model_seed.json` and `room_info_with_location.json`
to create 4–6 new goals per family. Run the schema test after each batch of 10. Submit the
final library for author review before locking.

### 2.4 Splits
- **Dev split.** Random 10 goals (1–2 per scene_family). Use during development; do not
  report numbers from these.
- **Test split.** Remaining 40 goals. All reported numbers come from this split unless stated.
- **OOD split.** Hold out one scene_family (`open_space_navigation`) entirely from any
  prompt-engineering or hyperparameter selection. Report separately in §6.3.
- **Seeds.** `{17, 23, 42}`. Every method × goal pair runs 3 times. Report mean ± 95% CI
  bootstrap (1000 resamples).

### 2.5 Method M (full system)

```
Input: goal g, world W, projection P
1. bundle ← merge(RuleBasedGenerator(g), WorldDerivedGenerator(g, W),
                  AiTownDerivedGenerator(g, P), LLMAugmentedGenerator(g, W))
2. preferred ← argmax_{c ∈ bundle[s]} c.score_hint  for each slot s
3. A_0 ← AOGAssembler.assemble(g, bundle, preferred)
4. A* ← MCMC search over AOG space:
       - 200 steps, temperature 0.08
       - propose via _propose() (parameter / evidence-policy / coordinated / replace)
       - move-family weights adapted from current breakdown (aog_search.py:146)
       - score with score_aog_with_ai_town(g, A, W, P)
       - accept on Metropolis criterion
5. return A*
```

**LLMAugmentedGenerator (new — codex builds).** For each searchable slot, prompt the
generator LLM to produce 3 candidates conditioned on the goal, world primitives, and
AI-town projection summary. Each candidate becomes a `SlotCandidate` with
`source="llm_augmented"`, `score_hint` set to a self-rated 0–1 score parsed from the LLM
output. Prompt template in `paper/prompts/llm_augmented_generator.txt` (see §3.4 of
BASELINES_AND_EVAL.md).

### 2.6 Scoring (frozen — do not retune weights)
We use `score_aog_with_ai_town()` exactly as in `aog_scoring.py`. The aggregate is

```
s_base = 0.24·goal + 0.20·grounding + 0.16·exec + 0.12·proc + 0.14·value + 0.14·compat
s_total = clip(0.78·s_base + 0.22·real_data_grounding, 0, 1)
hard_penalty = -0.20 if (goal_alignment < 0.99 or world_grounding < 0.60 or
                          exec < 0.60 or real_data_grounding < 0.50)
```

For **B1 (free-text)** the output is natural language. We parse it into an AOG via a
**reverse-parser** (codex builds `paper/reverse_parser.py`) that uses the LLM to extract
slot fillers from the free-text output, then scores the parsed AOG. This makes B1 a fair
comparison. The reverse-parser prompt is fixed and shared across all methods that need
parsing (see §3.5 BASELINES_AND_EVAL.md).

---

## 3. Main Experiment (§3 in paper)

### 3.1 Conditions

| Code | Method | Candidates | Search | Grounding score |
|---|---|---|---|---|
| B1 | Vanilla LLM | none (free text) | none | none |
| B2 | Schema-constrained LLM | none (LLM fills 5 slots in JSON) | none | none |
| B3 | Ours w/o grounding | rule + world + LLM-aug | MCMC | `score_aog` only |
| B4 | Ours w/o search | rule + world + LLM-aug + AI-town | none (greedy by score_hint) | `score_aog_with_ai_town` |
| B5 | Ours w/o LLM candidates | rule + world + AI-town only | MCMC | `score_aog_with_ai_town` |
| **M** | **Ours (full)** | rule + world + AI-town + LLM-aug | MCMC | `score_aog_with_ai_town` |

B5 is added to isolate "is the LLM's contribution to candidate generation actually helping?"
— if M ≈ B5, the LLM-augmented generator is dead weight and we should report that honestly.

### 3.2 Per-run output
For each (method, goal, seed), record:
- `total`, all 7 score components, hard_constraints_ok
- violations list
- search trace (M, B3, B5): full `AOGSearchTrace` log
- wall-clock time, LLM token counts (input + output)
- final AOG serialized to JSON

### 3.3 Reported numbers
- Aggregate: mean ± 95% CI over (40 test goals × 3 seeds = 120 runs/method)
- Per-component breakdown (table)
- Win rate vs M: fraction of (goal, seed) pairs where method ≥ M's score
- Hard-constraint satisfaction rate

### 3.4 Statistical tests
- Paired bootstrap (1000 resamples) for M vs each baseline on `total`. Report p-values
  Bonferroni-corrected for 5 comparisons.
- We will *not* claim significance below p=0.01 after correction.

---

## 4. Ablation Study (§4 in paper)

All ablations modify M only. Run on test split, 3 seeds.

| Code | Modification | Expected effect |
|---|---|---|
| A1 | Uniform move-family weights (`weights = {f: 1.0 ∀ f}`) | drop in convergence speed and final score |
| A2 | Random candidate selection (ignore score_hint, random in `_initial_preferred` and replacement) | sharp drop |
| A3 | No hard-constraint penalty (set penalty = 0) | search wastes steps on infeasible regions |
| A4 | Search steps ∈ {50, 100, 200, 500} | diminishing returns curve |
| A5 | No coordinated trigger-evidence move | small but measurable drop on attendance + property goals |
| A6 | Only AND evidence policy (no OR swap) | rigidity penalty on goals with weak evidence channels |

**Implementation (codex).** Add CLI flags to `paper/run_search.py`:
`--ablate-uniform-weights`, `--ablate-random-candidates`, `--ablate-no-hard-penalty`,
`--steps`, `--ablate-no-coordinated`, `--ablate-and-only`. Each flag wraps the existing
`AOGSearch` class without modifying `src/`. Build via subclassing.

---

## 5. Candidate-Quality Sensitivity Analysis (§5 — paper's main insight)

This is the chapter that turns the paper from "yet another structured generation system"
into something insightful. **Do not skip; do not shrink.**

### 5.1 Protocol

For each slot type `s ∈ {SCOPE, TRIGGER, NORM, EVIDENCE, PROCEDURE}` (5 conditions):
1. Run M normally to compute the baseline score per goal.
2. **Degrade slot s.** In the candidate bundle, replace all candidates for slot `s` with
   *random* candidates of the same slot type sampled from a pool of distractor candidates
   built once over the full goal library. Distractors are real candidates from *other goals*'
   bundles, not synthetic noise.
3. Re-run M with the degraded bundle. Record final score.

This isolates "how much does *this* slot's candidate quality matter to the final score?"

We run 5 slot conditions × 40 goals × 3 seeds = 600 runs.

### 5.2 Reported quantities
- **Score loss table.** For each (slot, goal_category) cell: mean Δscore = baseline − degraded.
- **Heatmap.** slot type × scene_family → mean Δscore.
- **Decomposition.** Which sub-component of `total` accounts for the loss? E.g., degrading
  TRIGGER may primarily hurt `compatibility`; degrading EVIDENCE may primarily hurt
  `world_grounding`. Report breakdown.

### 5.3 Hypothesis to be tested (preregister-style)

> H_sens: TRIGGER and EVIDENCE degradations cause Δscore ≥ 0.10 on average; PROCEDURE
> degradation causes Δscore ≤ 0.03 on average.

If H_sens is rejected, we still publish the result — the surprise is the contribution. We
do not silently fish for a different framing.

---

## 6. Generalization (§6 in paper)

### 6.1 Cross-scene-family
Report main results sliced by `scene_family` (7 cells × 6 methods). Use the same 40-goal
test split — the 7 OOD-held-out goals are reported separately.

### 6.2 Cross-model (generator LLM)
Re-run M and B2 (schema-constrained — the strongest baseline) with `gpt-4o` instead of
`claude-sonnet-4-6`, on the dev+test split's intersection with 10 randomly sampled goals
(stratified by scene_family). 10 goals × 3 seeds × 2 methods × 2 LLMs = 120 runs.

If M-with-gpt-4o still beats B2-with-claude-sonnet-4-6, the method's gain is robust to
generator choice.

### 6.3 OOD scene family
On the held-out `open_space_navigation` family (7 goals), report all methods. **No prompt
or hyperparameter tuning ever sees these goals.** This is the cleanest generalization signal.

---

## 7. LLM-Judge Quality Evaluation (§7 in paper)

### 7.1 Setup
- Sample 200 (goal, AOG) pairs uniformly across methods and goals.
- Each judge sees: the atomic goal, the rendered NL charter clause (from `nl_renderer.py`),
  and a short rubric. Judge does not see method identity.
- 4 dimensions, each 1–5 Likert: **specificity, executability, value-alignment, overall**.
- Each pair scored by 2 judges (Claude Opus + GPT-4o). Take mean.

### 7.2 Spot-check (author manual eval)
Author manually scores 50 of the 200 pairs (stratified across methods). Report:
- Cohen's κ between author and each LLM judge
- Mean absolute difference
- Per-dimension correlation (Pearson)

Acceptable threshold: κ ≥ 0.4 ("moderate"). If below, we report the LLM judge as a
**proxy** rather than ground truth and rely on the automatic AOG score as the primary metric.

### 7.3 Cross-validation of automatic score
Compute Spearman correlation between automatic `s_total` and LLM-judge mean overall score
across the 200 pairs. Report. If ρ ≥ 0.5, the automatic score is a reasonable proxy and the
heavy lifting in §3-§6 stands.

---

## 8. Pseudocode Summary

### 8.1 Per-run pipeline
```python
def run_one(method, goal, seed, world, projection):
    if method == "B1":
        text = llm_freeform(goal, model, seed)
        aog = reverse_parse(text, goal)
    elif method == "B2":
        aog_dict = llm_schema(goal, slot_schema, model, seed)
        aog = build_from_dict(aog_dict, goal)
    elif method == "B3":  # ours w/o grounding
        bundle = candidates(goal, world, include_ai_town=False, with_llm=True)
        aog = search(bundle, goal, world, scorer=score_aog,
                     adaptive=True, steps=200, seed=seed)
    elif method == "B4":  # ours w/o search
        bundle = candidates(goal, world, include_ai_town=True, with_llm=True)
        aog = greedy_assemble(bundle, scorer=score_aog_with_ai_town)
    elif method == "B5":  # ours w/o LLM candidates
        bundle = candidates(goal, world, include_ai_town=True, with_llm=False)
        aog = search(bundle, goal, world, scorer=score_aog_with_ai_town,
                     adaptive=True, steps=200, seed=seed)
    elif method == "M":   # full
        bundle = candidates(goal, world, include_ai_town=True, with_llm=True)
        aog = search(bundle, goal, world, scorer=score_aog_with_ai_town,
                     adaptive=True, steps=200, seed=seed)
    return aog, score_aog_with_ai_town(goal, aog, world, projection)
```

### 8.2 Ablation wrapper
```python
class AblatedAOGSearch(AOGSearch):
    def __init__(self, *, ablate_uniform_weights=False,
                 ablate_random_candidates=False,
                 ablate_no_hard_penalty=False,
                 ablate_no_coordinated=False, **kwargs):
        super().__init__(**kwargs)
        self._uniform = ablate_uniform_weights
        self._random_cand = ablate_random_candidates
        self._no_hard = ablate_no_hard_penalty
        self._no_coord = ablate_no_coordinated

    def _family_weights(self, breakdown):
        if self._uniform:
            return {f: 1.0 for f in MoveFamily}
        return super()._family_weights(breakdown)

    def _initial_preferred(self, bundle):
        if self._random_cand:
            return {s: self.random.choice(items) for s, items in bundle.candidates.items()}
        return super()._initial_preferred(bundle)
    # ... etc
```

### 8.3 Candidate-quality sensitivity
```python
def degrade_slot(bundle, slot_type, distractor_pool, rng):
    degraded = deepcopy(bundle)
    distractors = distractor_pool[slot_type]   # list[SlotCandidate] from other goals
    n = len(degraded.candidates.get(slot_type, []))
    degraded.candidates[slot_type] = rng.sample(distractors, k=min(n, len(distractors)))
    return degraded
```

---

## 9. Compute & Reproducibility

### 9.1 Single-run cost (estimates)
- M / B3 / B5: 1 LLM-aug candidate-gen call (~3K input + 1.5K output tokens)
              + 200 search steps × ~0 LLM calls = bounded.
- B1: 1 freeform call (~1K in + 2K out) + 1 reverse-parse call (~3K in + 1K out).
- B2: 1 schema-constrained call (~2K in + 1.5K out).
- B4: 1 candidate-gen call (no search).

### 9.2 Token budget (see §10 below for full breakdown)
Total estimated tokens: ~8M input + ~3.5M output for Claude Sonnet across the full
experiment grid. Roughly $80–120 for Sonnet generator + $30–50 for GPT-4o cross-model
slice + $40–60 for Opus+GPT judge.

**Add a 50% buffer.** Budget cap: $400.

### 9.3 Reproducibility checklist
- [ ] All seeds in `paper/configs/seeds.json`.
- [ ] All prompts in `paper/prompts/*.txt` with version hashes.
- [ ] All goal data in `data/atomic_goal_library_v2.json` checked in.
- [ ] Judge prompts and rubric in `paper/prompts/judge_*.txt`.
- [ ] Each run writes a JSON record to `paper/runs/{method}_{goal}_{seed}.json`.
- [ ] One CLI: `python paper/run_all.py --config paper/configs/main.yaml`.

---

## 10. Token Cost Budget (detailed)

Assumes Claude Sonnet 4.6 input $3/M, output $15/M; Claude Opus 4.7 input $15/M, output
$75/M; GPT-4o input $2.5/M, output $10/M.

| Component | Calls | Avg in tok | Avg out tok | Total in | Total out | Cost |
|---|---|---|---|---|---|---|
| §3 main, M+B3+B5 (LLM-aug cand-gen) | 3 × 120 = 360 | 3,000 | 1,500 | 1.08M | 0.54M | $11.4 |
| §3 main, B1 (freeform + reverse-parse) | 120 + 120 = 240 | 2,000 | 1,500 | 0.48M | 0.36M | $6.8 |
| §3 main, B2 (schema-constrained) | 120 | 2,500 | 1,500 | 0.30M | 0.18M | $3.6 |
| §3 main, B4 (cand-gen only) | 120 | 3,000 | 1,500 | 0.36M | 0.18M | $3.8 |
| §4 ablations A1–A6 (M variants × 6) | 6 × 120 = 720 | 3,000 | 1,500 | 2.16M | 1.08M | $22.7 |
| §5 sensitivity (M × 5 × 120) | 600 | 3,000 | 1,500 | 1.80M | 0.90M | $18.9 |
| §6.1 cross-scene-family | reuses §3 | — | — | — | — | $0 |
| §6.2 cross-model (M+B2 × gpt-4o, 60 runs) | 60 | 3,000 | 1,500 | 0.18M | 0.09M | **GPT** $1.4 |
| §6.3 OOD (7 goals × 6 methods × 3 seeds) | 126 LLM-aug | 3,000 | 1,500 | 0.38M | 0.19M | $4.0 |
| **Generator subtotal (Sonnet)** | | | | **6.8M** | **3.4M** | **$71.2** |
| §7 judge (200 pairs × 2 judges) | 200×2 = 400 | 3,500 | 800 | 1.4M | 0.32M (each) | |
| — Opus | 200 | 3,500 | 800 | 0.7M | 0.16M | $22.5 |
| — GPT-4o | 200 | 3,500 | 800 | 0.7M | 0.16M | $3.4 |
| **Total est.** | | | | | | **~$98.5** |
| **+50% buffer** | | | | | | **~$148** |

If we hit $200 we stop and re-plan. Cost monitoring lives in `paper/utils/cost_tracker.py`
(codex builds; logs every call's tokens to a SQLite file).

---

## 11. Risks & Mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| Reverse-parser is unreliable for B1 | High | Hand-validate on 10 dev goals; if accuracy < 80%, drop B1 and rely on B2 as the LLM baseline; report B1 as "best-effort comparison" only. |
| LLM-aug candidate generator hallucinates ungrounded payloads | Medium | Filter: post-process LLM candidates and drop any whose payloads don't appear in `world.actions/observables/scenes` or AI-town projection. Log filter rate. |
| 200 search steps is not enough | Low | A4 ablation explicitly tests step count; pivot main config to 500 if 200 is sub-optimal on dev. |
| LLM-judge κ too low (< 0.4) | Medium | Fall back to: automatic score is primary; LLM-judge is a sanity check only. The paper's quantitative claims rely on automatic score. |
| Scope creep (cross-model, OOD, extra ablations) | High | This document is the contract. New experiments require author sign-off. Each one costs ~1 day. |
| Goal library extension introduces schema bugs | Medium | Run `tests/test_atomic_goal_library.py` after every batch of 10. Any failing goal is dropped, not patched. |

---

## 12. Timeline & Owner Assignment

| Day | Deliverable | Owner |
|---|---|---|
| D1 | This doc + OUTLINE.md + BASELINES_AND_EVAL.md | Claude (done) |
| D2 | Goal library extension to 50; `LLMAugmentedGenerator` impl; reverse-parser impl | codex |
| D3 | All 6 baselines runnable end-to-end on 1 dev goal; cost tracker | codex |
| D4 | Main experiment full grid (§3) | codex |
| D5 | Main experiment results + first table draft | codex → Claude |
| D6 | Ablation grid (§4) | codex |
| D7 | Ablation results + sensitivity scaffolding | codex → Claude |
| D8 | Sensitivity analysis (§5) — full grid | codex |
| D9 | Generalization (§6) — all three slices | codex |
| D10 | LLM judge runs + author spot-check | codex + author |
| D11 | Method + Experiments + Analysis sections of paper | Claude |
| D12 | Intro + Related Work + Discussion + Limitations | Claude |
| D13 | Figures, tables polish, full read-through | Claude + author |
| D14 | Final formatting, EMNLP submission | author |

---

## 13. Definition of Done

A run is "done" when:
- ✅ All 6 main-experiment cells filled, with 3 seeds each
- ✅ A1–A6 ablations complete for M
- ✅ §5 sensitivity 5×40×3 grid complete
- ✅ §6.1, §6.2, §6.3 grids complete
- ✅ §7 judge eval on 200 pairs done with author spot-check on 50
- ✅ All numbers reproduce from `paper/run_all.py` on a fresh checkout
- ✅ Token budget under $200 actual spend
- ✅ Cost tracker SQLite committed with every cell logged

The paper is "done" when:
- ✅ 8 pages exactly (EMNLP long format)
- ✅ Every claim in §1 is backed by a table or plot in §3-§7
- ✅ Limitations section honestly addresses each item in §11
- ✅ Reproducibility appendix points to paper/configs/main.yaml
