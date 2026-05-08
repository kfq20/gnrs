# Paper Outline — Grounded Structured Search for Normative Rule Synthesis

**Working title (for now).** *Grounded Structured Search Beats Free-form Generation for
Normative Rule Synthesis: Where Candidate Quality Actually Matters*

**Target.** EMNLP 2026 Main, Long (8 pages content + unlimited refs + appendix).

**Length budget.** Numbers below are rough — they will shift after we see the figures.

| § | Section | Pages | Status before experiments | Status after experiments |
|---|---|---|---|---|
| 1 | Introduction | 1.0 | Draft 80% | Final |
| 2 | Related Work | 0.75 | Draft 60% | Final |
| 3 | Task & Formalization | 1.0 | Draft 100% | Tighten |
| 4 | Method | 1.5 | Draft 100% | Tighten + add fig |
| 5 | Experimental Setup | 0.75 | Draft 100% | Final |
| 6 | Main Results | 1.0 | Skeleton | Fill from §3 EXPERIMENT_DESIGN |
| 7 | Ablation & Sensitivity Analysis | 1.5 | Skeleton | Fill from §4–§5 |
| 8 | Generalization & Judge Validation | 0.75 | Skeleton | Fill from §6–§7 |
| 9 | Discussion, Limitations, Conclusion | 0.5 | Empty | Write last |
| 10 | References | unlimited | — | — |
| 11 | Appendix | unlimited | — | Prompts, full tables |

Total content: ~8.0 pages. **Cuttable if we overflow:** trim §2 Related Work; collapse §8.1
into §6.

---

## 1. Introduction (1 page)

**Goal of this section.** Sell the framing in 4 paragraphs. Reviewer should know within the
first paragraph what task we tackle and why structure matters.

- **¶1 The problem.** LLMs can write organizational rules in natural language, but the rules
  must be (a) anchored to a goal, (b) executable in a concrete world, (c) procedurally
  complete (exception, enforcement, appeal). Free-form text fails silently on all three.
  Concrete example: a charter clause for "ensure shift workers check in/out" — show a B1
  output that *sounds* fine but specifies untraceable evidence ("manager judgment") and an
  M output that grounds to `checkin_log + checkout_log`. *(Pull a real run from §3 main
  experiment for this contrast.)*

- **¶2 What's been tried.** Schema-constrained decoding produces structured output but
  ignores world feasibility — the structure is empty if its payloads are ungrounded. Tool-
  augmented agents call APIs but don't reason over rule design. Symbolic planners need
  hand-crafted operators. None of these address the *joint* problem of structure + grounding
  + procedural completeness.

- **¶3 Our approach.** We formalize normative rule synthesis as **structured search over an
  AOG template with simulation-grounded scoring**. The AOG fixes a 5-slot topology
  (SCOPE, TRIGGER, NORM, EVIDENCE, PROCEDURE); a candidate-generation step produces
  per-slot fillers from rule-based, world-derived, AI-town-derived, and LLM sources; an
  MCMC search optimizes the assembled clause under a multi-dimensional score that includes
  grounding to a concrete simulation snapshot (286 actions, 3,285 resources, 38 rooms).

- **¶4 Contributions.** *(state crisply, 4 bullets — these mirror EXPERIMENT_DESIGN §1)*
  1. Task formalization for normative rule synthesis with a reusable AOG template and
     evaluation protocol.
  2. A simulation-grounding score that anchors generated clauses to a concrete world.
  3. A structured-search method combining LLM and rule-based candidate generators with
     adaptive move-family scheduling, beating LLM-only baselines by **X.X** points.
  4. A sensitivity analysis revealing **TRIGGER and EVIDENCE candidate quality dominate
     final clause quality, while PROCEDURE is near-flat** — a design lesson for any
     structured generation system.

**Figure 1.** Side-by-side: vanilla-LLM clause vs M clause for the same goal. Highlight
ungrounded vs grounded payloads, missing vs present procedure branches.

---

## 2. Related Work (0.75 page)

Three threads, one paragraph each.

- **¶1 Structured generation with LLMs.** Constrained decoding (Picard, Outlines, GBNF),
  schema-guided JSON, plan-then-write. Cite key 2023–2025 work. Position: we go further
  than schema constraints by adding *search* and *simulation grounding*.
- **¶2 LLM agents in simulated worlds.** Generative Agents, Voyager, AI-town-style
  simulations. We use AI-town as a *grounding source* not a *behavior generator* — novel
  framing.
- **¶3 Norm/rule generation.** Legal NLP (statute drafting), normative reasoning, contract
  generation. Most prior work is parsing, not synthesis. Our task is synthesis with
  executable grounding.

**To-find papers (codex helps with quick search on D8–D9):** at least 5 cites in each
thread, ≥3 from 2024–2025. Author final picks before submission.

---

## 3. Task & Formalization (1 page)

- **3.1 Inputs and outputs.** Define `AtomicGoal` (roles, scenes, required/forbidden actions,
  required evidence/observables, value vector) and `CharterAOG` (5-slot DAG). Tiny
  example AOG drawn out (Figure 2).
- **3.2 The 5-slot template.** Why these five slots? Each maps to a distinct semantic role:
  WHO (SCOPE), WHEN (TRIGGER), WHAT (NORM_BODY), HOW-VERIFIED (EVIDENCE_POLICY),
  WHAT-IF (PROCEDURE). Cite organizational-theory provenance briefly.
- **3.3 Scoring dimensions.** Six components — goal alignment, world grounding, executability,
  procedural completeness, value alignment, compatibility — plus AI-town real-data grounding.
  Hard constraints. Equation block reproduces §2.6 of EXPERIMENT_DESIGN.
- **3.4 The simulation world.** Briefly describe AI-town: 38 rooms with 3D coordinates, 286
  child actions, 3,285 resources tagged with semantic properties (boredom, hunger, color).
  Why this matters for grounding.

**Figure 2.** AOG template with example terminals filled in. One slot left blank to
illustrate where search optimizes.

---

## 4. Method (1.5 pages)

- **4.1 Pipeline overview.** Diagram (Figure 3): goal → candidate generation → assembly →
  MCMC search → final AOG. Annotated with which steps use the LLM, which use rules, which
  use the world model.
- **4.2 Candidate generators.** Four sources: rule-based (templates), world-derived
  (grounded primitives), AI-town-derived (simulation entities), and LLM-augmented (3
  candidates per slot via Sonnet). Each yields `SlotCandidate` with a `score_hint`.
- **4.3 Search.** AOG state space; four operator types (REPLACE_SLOT, PARAMETER_ONLY,
  EVIDENCE_POLICY_SWAP, COORDINATED_TRIGGER_EVIDENCE). Adaptive move-family weights
  (cite `aog_search.py:146`-style equation). Metropolis acceptance with temperature 0.08.
  Algorithm box (Algorithm 1) that mirrors §8.1 of EXPERIMENT_DESIGN.
- **4.4 Simulation-grounded score.** Mathematical statement of `score_aog_with_ai_town`:
  base score + 0.22 × real_data_grounding, with hard constraint `real_data_grounding ≥
  0.50`. Define `real_data_grounding` as direct/inferred/missing weighted match against
  the AI-town projection (action_projection, scene_projection, resource_projection,
  evidence_projection, observable_projection).

**Figure 3.** Pipeline diagram.
**Algorithm 1.** Search loop.

---

## 5. Experimental Setup (0.75 page)

- **5.1 Goal library.** 50 atomic goals across 7 scene families and 3 categories. Held-out
  family: `open_space_navigation`. Stratified test/dev/OOD split.
- **5.2 Models.** Generator: Claude Sonnet 4.6 (main), GPT-4o (cross-model). Judge: Claude
  Opus 4.7 + GPT-4o. Hyperparameters from §2.2 of EXPERIMENT_DESIGN.
- **5.3 Baselines.** B1 vanilla LLM, B2 schema-constrained, B3 ours-w/o-grounding, B4 ours-w/o-search, B5 ours-w/o-LLM-candidates. Full prompts in appendix.
- **5.4 Metrics.** Aggregate `total`, per-component breakdown, hard-constraint satisfaction
  rate, win-rate vs M, statistical tests via paired bootstrap.
- **5.5 Reproducibility.** Public code release, all seeds + configs.

---

## 6. Main Results (1 page)

- **6.1 Aggregate scores.** Table 1: rows = methods, cols = total + 7 components +
  hard_ok rate + win-rate. Highlight M as best.
- **6.2 Statistical significance.** Paired bootstrap p-values, Bonferroni-corrected. Brief
  prose summary.
- **6.3 Necessity of components.** B3 (no grounding) and B4 (no search) both fall below B2
  (schema-only). This says **both** grounding and search are needed.
- **6.4 LLM candidates contribution.** Compare M vs B5 (no LLM candidates). State whether
  the LLM helps and by how much. Honest reporting: if M ≈ B5, write "the LLM-augmented
  generator does not add measurable value over our rule+world+AI-town generators —
  suggesting that for this task, careful symbolic candidate engineering is competitive
  with LLM expansion."

**Table 1.** Main results.
**Figure 4.** Per-component radar / bar plot of M vs B2 across 7 components.

---

## 7. Ablation & Sensitivity Analysis (1.5 pages — paper's heart)

- **7.1 Ablations on M.** Table 2: A1 uniform weights, A2 random candidates, A3 no hard
  constraints, A4 step count {50,100,200,500}, A5 no coordinated move, A6 AND-only evidence.
  Each row gives Δscore vs M. Discussion: which design choices actually matter.
- **7.2 Candidate-quality sensitivity (§5 of EXPERIMENT_DESIGN).** This is the centerpiece.
  - Table 3: 5 slots × 3 categories Δscore matrix.
  - Figure 5 (heatmap): slot × scene_family Δscore. Hot cells = bottleneck slots.
  - Decomposition: which sub-component absorbs the loss when each slot is degraded.
    (Tells reader the *mechanism*, not just the magnitude.)
- **7.3 Insight.** State explicitly: TRIGGER and EVIDENCE dominate; PROCEDURE is near-flat.
  Discuss what this means for designers of structured generation systems —
  *invest your candidate-engineering budget in the slots that connect rule to world*. If
  the hypothesis fails, write the alternative finding honestly.

**Table 2.** Ablations.
**Table 3.** Slot × category sensitivity.
**Figure 5.** Heatmap.

---

## 8. Generalization & Judge Validation (0.75 page)

- **8.1 Cross-scene-family.** Brief: M wins in all 7 families (or report exceptions).
  Compact table or small bar chart.
- **8.2 Cross-model.** M beats B2 with both Sonnet 4.6 and GPT-4o. One sentence + small
  table.
- **8.3 OOD scene family.** Held-out `open_space_navigation` results. M still leads (or
  state if it doesn't — that's a real limitation worth surfacing).
- **8.4 LLM-judge agreement.** κ between author and Opus / GPT-4o judges. Spearman ρ
  between automatic score and judge mean. If ρ ≥ 0.5, brief prose; if not, explicit
  caveat.

**Table 4.** Cross-model + OOD results.
**Table 5.** Judge agreement (κ, ρ).

---

## 9. Discussion, Limitations, Conclusion (0.5 page)

- **9.1 Why structure helps.** One paragraph: structure provides a *handle* the search can
  manipulate; free-form generation has no manipulable substrate.
- **9.2 Why grounding helps.** One paragraph: grounding turns a soft preference into a hard
  signal that the search can chase.
- **9.3 Limitations.** Explicitly list:
  - English/Chinese only; rule-based templates are domain-specific (organizational/managerial).
  - AI-town is one simulation; the grounding mechanism transfers but the projection must be
    rebuilt per world.
  - LLM-judge is a noisy proxy; we report κ and ρ for transparency.
  - No human user study with actual rule designers (would strengthen but is out of scope).
- **9.4 Conclusion.** Restate: structure + grounding + search beats free-form, and the
  bottleneck slots are where rules touch the world.

---

## 10. References (unlimited)

Target ~40 cites. Heavy on:
- Constrained decoding & schema-guided generation (8–10)
- LLM agents in simulation (5–7)
- Norm / rule / legal NLP (5–7)
- AOG / structured representation (4–5)
- Search methods for generation (5–6)
- Evaluation methodology (4–5)

---

## 11. Appendix

- **A. Prompts.** Every prompt verbatim (B1, B2, LLM-aug, judge, reverse-parse).
- **B. Goal library.** Full list of 50 goals with category and scene_family.
- **C. Per-goal results.** Score breakdown for every (method, goal, seed). One big table.
- **D. Search trace examples.** 3 traces: easy goal converging fast, hard goal slow,
  pathological case where search gets stuck (and why).
- **E. Reproducibility.** Exact commit, env, command line for each table.

---

## Writing rules of thumb (for me, Claude, when I draft)

- **Don't oversell.** If M only beats B2 by 0.04, say "modest but consistent improvement"
  not "substantial".
- **Surface negatives.** If B5 ≈ M, that's a finding, not a failure. Lead with it.
- **One claim per paragraph.** Reviewers skim; complex paragraphs get misread.
- **Tables earn their space.** Every table either supports a claim in the prose or gets
  cut to appendix.
- **No throat-clearing.** First sentence of each section makes a substantive statement.

## What can be drafted before experiments finish

| Section | Draftable on D2 | Needs results |
|---|---|---|
| 1 Intro (¶1, ¶2, ¶3) | yes | ¶4 numbers |
| 2 Related Work | yes | — |
| 3 Task & Formalization | yes | — |
| 4 Method | yes | — |
| 5 Experimental Setup | yes | — |
| 6 Main Results | scaffolding | numbers |
| 7 Ablation & Sensitivity | scaffolding + interpretation template | numbers |
| 8 Generalization | scaffolding | numbers |
| 9 Discussion | partial (limitations) | discussion ties to results |

Plan: I draft §1–§5 + §9 limitations on D11; fill §6–§8 + §9 discussion on D12 once codex
hands over results.
