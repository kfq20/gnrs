# Why v2 — Reviewer-Anticipated Changes from v1

This file exists so that future-me, codex, and the user can reconstruct *why* the plan
changed between v1 (drafted morning of D1) and v2 (drafted afternoon of D1 after critical
feedback). The v1 docs are archived under `archive_v1/`. Read v2 docs (`EXPERIMENT_DESIGN.md`,
`OUTLINE.md`, `BASELINES_AND_EVAL.md`) for the actual plan; this file only explains the
deltas.

---

## The framing problem v1 had

v1's contribution pitch was effectively "we built an AOG + MCMC pipeline for charter
synthesis and it works." That reads as a **systems paper** to an EMNLP reviewer. The
canonical EMNLP rejection of a systems paper goes:

> "Interesting engineering, but the NLP contribution is unclear. The 'task' is defined
> only by the authors' simulator. The evaluation depends on the authors' own scoring
> function. The baselines are weak. Recommend Findings or another venue."

We can avoid every line of that paragraph if we reframe to a **task + benchmark + analysis
paper**, which is exactly what EMNLP wants in the Generation, NLP & Symbolic Reasoning,
and Resources & Evaluation tracks.

---

## Six anticipated reviewer attacks → six v2 changes

### Attack 1: "This is a system paper, not an NLP paper."
**v1 problem.** Title and intro centered on the AOG pipeline.
**v2 change.** Reframe as **Grounded Normative Rule Synthesis (GNRS)** — a new structured
NLG task. The pipeline is one *method* for the task, not the contribution. Three
contributions:
1. **Task & benchmark** (GNRS with 120 goals, 2 world seeds, 50 human references).
2. **Method** (structured search with simulation-grounded candidates).
3. **Analysis** (slot-wise sensitivity reveals TRIGGER/EVIDENCE bottleneck).

Working title is now diagnostic-flavored: *"Where Does Grounding Fail in Normative Rule
Generation? A Diagnostic Benchmark and Slot-wise Sensitivity Analysis."*

**Why this works.** Reviewers can map us to "Resources & Evaluation" or "Generation"
tracks immediately. The diagnostic insight (Contribution #3) is the single most-citable
piece of work.

### Attack 2: "Search uses score A and you report score A — that's evaluator leakage."
**v1 problem.** `score_aog_with_ai_town` was both the search objective and the headline
metric. Any score gain from search is by construction reflected in that metric.
**v2 change.** **Strict scorer / evaluator separation.**
- `s_search`: existing `score_aog_with_ai_town`. Used **only** as the MCMC objective.
  Reported in appendix.
- `s_eval`: a *new* rubric-based evaluator (`paper/eval/independent_scorer.py`)
  designed to include dimensions `s_search` cannot directly optimize: linguistic
  fluency, professional readability, cross-context applicability, faithfulness to
  goal intent. **This is the headline metric.**
- LLM-judge consensus + author blind eval are independent additional metrics.

We additionally report **ρ(s_search, s_eval)** and **ρ(s_search, human)** explicitly so
reviewers can see we're not hiding correlation.

**Why this works.** It pre-empts the most common attack on simulator-evaluation papers.
We're saying: "even by a metric the search cannot game, the method wins."

### Attack 3: "B2 is a strawman LLM baseline."
**v1 problem.** B2 was single-shot schema-constrained generation. M had hundreds of search
steps. Of course M wins.
**v2 change.** Add three strong LLM baselines that match M's compute / token budget:
- **B2-N** Schema + best-of-N (N=8) rerank using `s_search`. Same scorer, same compute
  level, no AOG or symbolic candidates.
- **B2-R** Schema + 2 rounds of self-refine, with the `s_eval` rubric in the prompt
  (the LLM gets to *see* what it's judged on, which is itself a reasonable LLM workflow).
- **B2-G** Schema + grounding prompt: world primitives and AI-town projection summary
  injected, but no search and no AOG decomposition.

M now has to beat **the strongest reasonable LLM workflow**, not a single API call.

**Why this works.** It's the most common reviewer concern about LLM-vs-symbolic comparisons
and addressing it heads-on protects against the dismissive "you didn't compare to a real
baseline" critique.

### Attack 4: "50 goals is too small for an EMNLP benchmark."
**v1 problem.** 50 goals total, 7 OOD. Statistically thin.
**v2 change.**
- 50 → **120 goals**, distributed across **8 scene families** (added `crisis_response`).
- **2 world seeds**: original AI-town + a perturbed variant (different room subset,
  resource swaps). Tests grounding robustness.
- **50 human-written reference clauses** (Claude drafts, user reviews) for BLEURT/BERTScore
  and human-preference anchoring.

We *did not* take the user's offer of 4-fold OOD CV (they declined for time), so we keep
the single hold-out family but write it explicitly as a limitation in §9 of the paper.

**Why this works.** 120 goals + 2 worlds + 50 references is "small but principled." The
paper's framing is **diagnostic benchmark**, not "huge benchmark we hope you'll use," so
size pressure is reduced.

### Attack 5: "The paper is full of JSON and score tables — where's the language?"
**v1 problem.** The whole evaluation pipeline operated on AOGs. The reader never saw NL.
**v2 change.**
- New §8 **Qualitative Analysis** (~0.5 page): 3-5 paired clauses (B2 vs M for the same
  goal). Annotate ungrounded vs grounded payloads, missing vs present procedure branches.
  This is the EMNLP reviewer's "do I trust this" check.
- BLEURT-20 and BERTScore against the 50 human references reported in main table.
- Figure 1 (cover figure) is now a **side-by-side NL clause comparison**, not a system
  diagram.

**Why this works.** Reviewers want to *see* the language quality difference. Numbers
without examples read as cherry-picked.

### Attack 6: "Human eval is a sanity check at the end — feels like an afterthought."
**v1 problem.** §7 had 50-pair author spot-check after LLM judge had already produced
results. Reviewer reads it as "they only added humans because they had to."
**v2 change.**
- Author blind eval is **100 pairs** and **runs before** LLM-judge eval. This eliminates
  LLM-anchoring bias on the author and means the human numbers are not contaminated by
  knowledge of LLM-judge results.
- Author eval is **table-1 material**, not appendix material. The main results table has
  three independent evaluator columns: `s_eval` (rubric), LLM-judge consensus, author
  blind. M wins on all three or we don't claim it wins.
- LLM-judge sample size up from 200 → 300 pairs to keep statistical power per method.

**Why this works.** Three independent evaluators agreeing is the gold standard for this
class of paper. It's also the cheapest ironclad defense against "your scorer is your
evaluator" attacks.

---

## What we cut (and why it's OK)

To stay in two weeks with the additions above:

- **Cut: §6.2 cross-model (GPT-4o re-running M+B2)**. Defer to camera-ready or a future
  paper. Disclose in §9 limitations: "single-generator-LLM study; cross-model robustness
  is left to future work." Reviewers usually accept this honestly-scoped framing for a
  diagnostic paper.

- **Cut: A4 search-step ablation across {50, 100, 200, 500}**. Reduce to {100, 200}. The
  step-count curve is a less interesting result than the slot-sensitivity heatmap; we
  trade compute for a stronger §7.

- **Cut: A5 no-coordinated-move ablation as a separate row**. Merge into A1 (uniform
  weights) — both stress the same axis (search machinery). One row instead of two saves
  120 runs.

- **Kept but de-scoped: cross-domain generalization**. We do not add a new domain (e.g.,
  game rules) — that would need 1-2 days to build and is too risky. The 2-world-seed
  design provides a proxy for grounding robustness without a new domain.

---

## v2 Cost & Time Impact (rough)

| Item | v1 | v2 | Δ |
|---|---|---|---|
| Goals | 50 | 120 | +70 |
| World seeds | 1 | 2 | +1 |
| Methods (B-series + M) | 6 | 9 | +3 (B2-N, B2-R, B2-G) |
| Main runs | 720 | ~3,240 | +2.5K runs (mostly LLM-only B2-* ones) |
| Sensitivity runs | 600 | 1,800 (5 slots × 120 goals × 3 seeds) | +1,200 |
| Human references | 0 | 50 | +50 (Claude drafts ~2 days, user reviews ~3 hrs) |
| Author blind eval | 50 pairs | 100 pairs | +50 |
| LLM judge | 200 pairs | 300 pairs | +100 |
| Cross-model (cut) | yes | no | — |
| Step-count ablation (reduced) | 4 settings | 2 settings | — |

**Token budget v1.** ~$148.
**Token budget v2.** ~$240–280, capped at $400.

The bulk of new cost is LLM-only baselines (B2-N runs 8x the LLM calls, but no search).
The independent-scorer rubric uses the LLM, adding ~$30. References use ~$10 of LLM time
for drafting.

---

## Six things the user must explicitly approve in v2 (besides the ones already approved)

These are open items I will resolve in EXPERIMENT_DESIGN.md v2 with my best judgment but
flag for user confirmation:

1. **Independent-scorer rubric design**: I will draft a 5-dimension rubric (specificity,
   executability, fluency, professional-readability, faithfulness) deliberately overlapping
   only partially with `s_search`'s 7 components. User to review the rubric in v2 doc.
2. **Scene-family `crisis_response` definition**: 8th family covers emergency/incident
   response goals. Will draft 15 goals for it in v2.
3. **World-seed perturbation strategy**: Drop 30% of rooms, swap 20% of resource families.
   Configurable. User can tune if too aggressive.
4. **References drafting workflow**: I draft 1-2 candidates per goal using the existing
   rule_based + world_derived seed templates as a starting point, then hand-rewrite each
   into a coherent NL clause. User reviews in batches of 10.
5. **Author eval scheduling**: 50 pairs Day 9, 50 pairs Day 10, before LLM-judge starts on
   Day 11. Tight but feasible.
6. **What if M ≈ B2-R?** If the strongest LLM baseline ties the full method, we have a
   different but still-publishable paper: "LLM self-refine matches structured search when
   given the rubric — but only when given the rubric. Without rubric exposure, structured
   search wins by X." This is the contingency framing we will adopt rather than fishing.

---

## Status

- **v1 archived** at `paper/archive_v1/{EXPERIMENT_DESIGN,OUTLINE,BASELINES_AND_EVAL}.md`.
- **v2 to write next**: in this session, in this order:
  1. `EXPERIMENT_DESIGN.md` (v2) — the main spec
  2. `OUTLINE.md` (v2) — paper section plan synced with v2 framing
  3. `BASELINES_AND_EVAL.md` (v2) — new baseline prompts + independent scorer + author eval

When all three are written, codex's D2 sprint can begin from the v2 docs.
