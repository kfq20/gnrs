# Paper Outline v2 — Where Does Grounding Fail in Normative Rule Generation?

**Working title.** *Where Does Grounding Fail in Normative Rule Generation? A Diagnostic
Benchmark and Slot-wise Sensitivity Analysis*

Title orientation: diagnostic, not "we built a system." Reviewer reads the title and
expects a benchmark + analysis paper. That's what we deliver.

**Target.** EMNLP 2026 Main, Long (8 pages content + unlimited refs + appendix).

**Length budget.**

| § | Section | Pages | v2 changes vs v1 |
|---|---|---|---|
| 1 | Introduction | 1.0 | Reframed: task-first not system-first |
| 2 | Related Work | 0.75 | Add NLG / grounded generation / structured generation threads |
| 3 | Task: Grounded Normative Rule Synthesis | 0.75 | **Promoted to its own section as primary contribution** |
| 4 | Benchmark: GNRS-120 | 0.75 | **NEW**: data + reference clauses |
| 5 | Method | 1.25 | Compressed; method is one of three contributions |
| 6 | Main Results | 1.0 | Three-evaluator main table |
| 7 | Ablation & Slot Sensitivity | 1.5 | Sensitivity is *the* punchline section |
| 8 | Generalization, Independence, Qualitative | 1.0 | New: scorer-eval independence + qualitative |
| 9 | Discussion, Limitations, Conclusion | 0.5 | Honest scoping |
| Appx | Reproducibility, full prompts, per-goal results | unlimited | |

Total content: ~8.5 pages. Will trim §2 and §5 to fit 8.

---

## 1. Introduction (1.0 page)

**Goal.** Sell the GNRS task in 4 paragraphs. Reviewer must know within ¶1 what the new
task is and why it's an NLP task.

- **¶1 The task and the language angle.** Organizational rules — charter clauses,
  workplace policies, game rules, multi-agent norms — are written in natural language but
  must be *grounded*: every action, evidence channel, and procedural branch has to map to
  something verifiable in the operational world. We name this task **Grounded Normative
  Rule Synthesis (GNRS)**. Free-form LLM generation produces fluent text that fails
  silently on grounding (untraceable evidence, hypothetical actions, incomplete procedures).
  Concrete example: shift-checkin clause where B1 says "manager monitors compliance" but M
  says "compliance verified by `checkin_log` AND `checkout_log` within shift window
  parameters"; show side by side as Figure 1.

- **¶2 Why prior work doesn't solve this.** Constrained decoding (Picard, Outlines, JSON-mode)
  enforces structure but ignores grounding — empty slots filled with hallucinated content.
  Tool-using agents call APIs but don't reason about rule design. Symbolic planners need
  hand-crafted operators and produce unreadable output. None handle *jointly*: structure +
  world grounding + procedural completeness + natural-language fluency.

- **¶3 Our approach: benchmark-first.** We construct a 120-goal benchmark across 8 scene
  families, two world seeds, and 50 human-written reference clauses (§4). We propose a
  method that decomposes the rule into 5 semantic slots and searches over candidates from
  rule-based, world-derived, simulation-derived, and LLM-augmented sources, scored against
  a simulation grounding signal (§5). We compare against 8 baselines — including
  **best-of-N rerank, self-refine, and grounding-prompt** strong LLM workflows — under three
  independent evaluators: an *independent rubric scorer*, LLM-judge consensus, and author
  blind eval (§6).

- **¶4 Three contributions.**
  1. **Task & benchmark.** GNRS as a structured-NLG task; GNRS-120 with 120 goals × 2
     world seeds × 50 human references; reproducible evaluation protocol with three
     independent evaluators.
  2. **Method.** Structured search with simulation-grounded candidates, beating the best
     LLM workflow we know how to build by Δ`s_eval` = X.X (95% CI [a, b]) under p < 0.01.
  3. **Diagnostic insight.** Slot-wise sensitivity reveals that **TRIGGER and EVIDENCE
     candidate quality dominate clause quality; PROCEDURE is near-flat**. The bottleneck
     in normative rule generation lies in *how rules touch the world*, not *what happens
     when they're violated*. This holds across goal categories, scene families, and a
     perturbed world seed.

**Figure 1.** Side-by-side B2 vs M clauses with grounded payloads highlighted.

---

## 2. Related Work (0.75 page)

Four short threads.

- **¶1 Grounded NLG / data-to-text.** WebNLG, ToTTo, schema-guided dialogue. We extend
  grounded NLG with normative-procedural structure.
- **¶2 Structured / constrained generation.** Picard, Outlines, GBNF, function-calling,
  guided decoding. Position: schema-guided JSON ≠ grounding; we show schema-only baselines
  fail on grounding.
- **¶3 LLM agents in simulators.** Generative Agents, Voyager, AI-town-style simulators.
  These use simulators as *behavior generators*. We use them as *grounding sources* — a
  reusable framing for any simulator-backed NLG task.
- **¶4 Norm / rule / legal NLP.** Statute parsing, contract analysis, normative reasoning.
  Most prior work parses; we synthesize. Briefly cite normative-multi-agent literature for
  context.

Find ≥ 5 cites per thread, ≥ 3 from 2024–2025. Codex helps with literature search D8–D9.

---

## 3. Task: Grounded Normative Rule Synthesis (0.75 page) — PRIMARY ARTIFACT

- **3.1 Inputs and outputs.** Atomic goal `g` (roles, scenes, required/forbidden actions,
  required evidence/observables, value vector) + world `W` + projection `P` → NL clause.
- **3.2 Quality dimensions** (formalized for the task, not the method):
  goal-alignment, world-grounding, simulation-grounding, procedural-completeness,
  value-alignment, fluency, professional readability.
- **3.3 What makes this an NLP task.** Output is prose, fluency and faithfulness are
  first-class, conditional generation under structured constraints, evaluation requires
  both symbolic checks and human judgment.
- **3.4 Position vs related tasks.** Table relating GNRS to schema-guided NLG, data-to-text,
  contract synthesis.

**Figure 2.** Task definition diagram: input → output with all constraints labeled.

---

## 4. Benchmark: GNRS-120 (0.75 page) — NEW PRIMARY ARTIFACT

- **4.1 Goal library construction.** 120 goals across 8 scene families × 4 categories.
  Construction protocol (extension from existing 20-goal seed library). Scene-family
  definitions in Appendix B.
- **4.2 Worlds.** AI-town `world_v1` + perturbed `world_v1_perturbed`. Why two worlds:
  test grounding robustness without building a new domain.
- **4.3 Human references.** 50 clauses, drafting protocol (Claude drafts, author reviews).
  Used for BLEURT/BERTScore and as a quality anchor in human eval.
- **4.4 Evaluation protocol.** Three independent evaluators (rubric scorer, LLM-judge,
  author). Discussed at length in §6 and §8.
- **4.5 Statistics.** Goal-count breakdown by family/category, vocabulary size, reference
  length distribution. One small table.

**Table 1.** GNRS-120 statistics.

---

## 5. Method (1.25 pages)

- **5.1 Pipeline.** Diagram (Figure 3): goal → 4-source candidate generation → AOG
  assembly → MCMC search → NL renderer.
- **5.2 5-slot AOG template.** SCOPE (who/where), TRIGGER (when), NORM_BODY (what is
  required/forbidden), EVIDENCE_POLICY (how detected), PROCEDURE (exception/enforcement/
  appeal). Why these five — semantic decomposition motivation.
- **5.3 Candidate generators.** Four sources: rule-based (templates), world-derived
  (grounded primitives), AI-town-derived (simulation entities), LLM-augmented (3 candidates
  per slot via Sonnet, with grounding filter). One paragraph each.
- **5.4 Search.** AOG state space, four operator types (REPLACE_SLOT, PARAMETER_ONLY,
  EVIDENCE_POLICY_SWAP, COORDINATED_TRIGGER_EVIDENCE). Adaptive move-family weights based
  on current breakdown. Algorithm 1.
- **5.5 Search scorer vs evaluation scorer.** *Brief* — full discussion in §8.2. State here
  that we deliberately separate `s_search` from `s_eval` to avoid evaluator leakage.

**Figure 3.** Pipeline.
**Algorithm 1.** Search loop pseudocode.

---

## 6. Main Results (1.0 page)

- **6.1 Three-evaluator headline table.** Methods × {`s_eval`, LLM-judge, author, hard_ok%,
  BLEURT-20}. M is best on all three evaluators. Bold the highest-by-evaluator cell;
  asterisk for stat-sig improvements over best LLM baseline.
- **6.2 Significance and effect sizes.** Paired bootstrap p-values + Cohen's d_z, Bonferroni-
  corrected for 8 comparisons. Two-sentence prose summary.
- **6.3 Necessity of components.** B3 (no grounding) and B4 (no search) drop below B2-G
  (the strongest LLM-only). State plainly: both grounding and search are necessary.
- **6.4 LLM-aug generator contribution.** Compare M vs B5. If M ≈ B5, that's a finding —
  rule+world+AI-town candidates are sufficient and the LLM-aug doesn't add value beyond
  noise. We report it honestly either way.

**Table 2.** Main three-evaluator results.

---

## 7. Ablation & Slot Sensitivity Analysis (1.5 pages — paper's heart)

### 7.1 Ablations on M (0.5 page)
- **Table 3.** A1 (uniform weights + no coordinated move), A2 (random candidates), A3 (no
  hard penalty), A4 (steps 100 vs 200), A6 (AND-only evidence). Δ`s_eval`. Discussion: which
  design choices matter.

### 7.2 Slot-wise sensitivity — central insight (1.0 page)
- **Protocol summary.** Degrade one slot's candidate pool with random distractors from
  other goals; rerun search; measure Δ`s_eval`.
- **Table 4.** 5 slots × 4 goal categories Δ matrix.
- **Figure 5.** Heatmap: slot type × scene family Δ`s_eval`.
- **Mechanism decomposition.** Which `s_eval` rubric dimension absorbs each slot's
  degradation? Often degrading TRIGGER hurts *executability*; degrading EVIDENCE hurts
  *executability* and *specificity*; PROCEDURE hurts *faithfulness* mildly. Report.
- **Robustness.** Same ranking on `world_v1_perturbed` (Table 5 mini).
- **Insight statement.** Explicitly: TRIGGER and EVIDENCE_POLICY dominate; PROCEDURE is
  near-flat. The bottleneck is the slots that *connect rule to world*, not the slots that
  describe what happens after a violation. Implication: when designing structured generation
  systems, invest candidate-engineering budget in world-touching slots.
- **If H_sens fails**: lead with the alternative finding. Don't fish.

---

## 8. Generalization, Independence, Qualitative (1.0 page)

### 8.1 OOD scene family (0.25 page)
- 12 held-out `open_space_navigation` goals. M still leads (or honestly state if it
  doesn't). Single hold-out; multi-fold CV deferred (limitation).

### 8.2 Scorer-evaluator independence (0.25 page) — IMPORTANT
- ρ(s_search, s_eval) = X (target ≤ 0.85)
- ρ(s_search, s_human) = X (target ≤ 0.90)
- κ(author, Opus), κ(author, GPT-4o), κ(Opus, GPT-4o)
- Take-away: M's gains are not artifacts of optimizing the search scorer.

### 8.3 World perturbation (0.25 page)
- M, B2-R, B5 on `world_v1_perturbed`. Show absolute scores and Δ vs world_v1. Grounding
  gains are robust to ~30% world churn.

### 8.4 Cross-model and cross-domain (deferred, but mention)
- One sentence in main text deferring; full discussion in §9 limitations.

### 8.5 Qualitative analysis (0.25 page) — REVIEWER NEEDS THIS
- 5 paired NL clauses (one per scene family), B2 vs M.
- Color-annotation legend: red = ungrounded, green = grounded, [missing] = absent slot.
- Include 1 failure case where M underperforms B2 — honest balance.

**Figure 6.** 5 paired clauses with color annotation.
**Table 5.** OOD + perturbed-world numbers (compact).
**Table 6.** Independence correlations + κ.

---

## 9. Discussion, Limitations, Conclusion (0.5 page)

- **9.1 Why slot decomposition + grounding works.** Search needs a manipulable substrate;
  free-form NLG provides none. Grounding turns soft preferences into hard signals.
- **9.2 What the bottleneck means.** Where rules touch the world is where they fail. Useful
  beyond GNRS for any structured-generation system whose output must be operationally
  verifiable.
- **9.3 Limitations.** Honestly enumerate:
  - Single generator LLM (cross-model deferred).
  - Single OOD hold-out scene family (no multi-fold CV).
  - Single domain (organizational rules); cross-domain deferred.
  - English-only.
  - Reference clauses authored by paper authors (not domain professionals); we acknowledge
    this is a pragmatic choice.
  - Simulator-bounded grounding: the projection is one snapshot of one simulator.
  - LLM-judge is a noisy proxy; we report κ vs human transparently.
- **9.4 Conclusion.** Restate three contributions; one-sentence punchline that the
  TRIGGER/EVIDENCE bottleneck is the actionable insight.

---

## 10. References (unlimited)

Target ~50 cites. Distribution targets in §2.

---

## 11. Appendix

- **A. Full prompts** (all versions, B1/B2/B2-N/B2-R/B2-G/LLM-aug/reverse-parser/judge/
  rubric).
- **B. Goal library** (all 120 goals + 12 OOD with category and scene_family).
- **C. Reference clauses** (50 with authoring notes).
- **D. World perturbation details.**
- **E. Per-goal results** for main experiment.
- **F. Search trace examples** (3: easy, hard, pathological).
- **G. Author eval rubric and protocol.**
- **H. Reproducibility** (commit hash, env, command line per table).

---

## Drafting plan (D11–D13)

| Order | Section | Can draft before results | Needs |
|---|---|---|---|
| 1 | §3 Task | yes | — |
| 2 | §4 Benchmark (without final stats) | yes | refs done |
| 3 | §5 Method | yes | — |
| 4 | §2 Related Work | yes | lit search D8 |
| 5 | §1 Intro ¶1–¶3 | yes | — |
| 6 | §1 ¶4 (numbers) | no | §6 results |
| 7 | §6 Main Results | scaffolding | results |
| 8 | §7 Ablation + Sensitivity | scaffolding + interpretation | results |
| 9 | §8 Generalization + Independence + Qualitative | scaffolding | results |
| 10 | §9 Discussion + Limitations | partial (limitations done) | discussion ties to results |

**Sequence**: D11 morning = §1–§5 + §9 limitations. D11 evening = §6, §7 fill. D12 = §8, §1¶4,
§9 discussion. D13 = polish, figures, references finalized.
