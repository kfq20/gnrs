# Baselines & Evaluation Protocol v2

This document specifies prompts, parameters, and evaluation protocol with enough precision
that any cell could be rerun from scratch. Every prompt is versioned. Any change to a
prompt requires bumping the version and re-running affected cells.

> **Rule.** All prompts live as text files in `paper/prompts/<name>.v<n>.txt`. The codepath
> reads the latest version unless `--prompt-version` is set. Configs record which version
> ran for each experiment. Diffs between versions are committed.

> **Rule.** When this doc says "the LLM scores something", that LLM call is *separate* from
> any LLM call inside the method being evaluated. We never re-use a generation call's
> response as a scoring signal.

---

## 1. Generation Hyperparameters (frozen across all baselines)

| Param | Value | Notes |
|---|---|---|
| temperature | 0.3 | Same for all methods to control for stochasticity. |
| max_tokens | 2048 | Sufficient for ~1500-token outputs. |
| top_p | default | API default. |
| stop sequences | none | We rely on JSON parsing or end-of-text. |
| retry policy | 3 attempts on HTTP/parse failure; backoff 1s/4s/16s. | Implemented in `paper/utils/llm_client.py`. After 3 failures: log, mark run `error`, do not silently skip. |
| seed (Anthropic) | not natively supported; we set our wrapper RNG seed and accept that LLM stochasticity per call is uncontrolled | Disclosed in §5.5 of paper. |
| seed (OpenAI) | passed via `extra_body={"seed": seed}` | |

Independent rubric eval and judge calls use **temperature=0.0** to ensure deterministic
scoring (modulo any non-determinism the API still has).

---

## 2. Baseline B1 — Vanilla LLM (free-form)

**File.** `paper/prompts/b1_vanilla.v1.txt`

**System prompt.**
```
You are an expert at drafting organizational rules and charter clauses. Given a management
goal, write a clear, complete charter clause in natural language that addresses the goal.
The clause should specify who it applies to, when it activates, what is required or
forbidden, what evidence supports judgment, and what happens for exceptions, enforcement,
and appeals.
```

**User template.**
```
Management goal:
{goal_name}

Description:
{goal_description}

Roles involved: {roles}
Scenes/locations: {scenes}
Required actions: {required_actions}
Forbidden actions: {forbidden_actions}

Write the charter clause as a single piece of well-organized prose. Do not use a JSON or
list format; write it as a clause an organization would actually adopt.
```

**Decoding.** Standard, no constraints.
**Post-processing.** NL output → reverse-parser (§5) → AOG → s_search; NL also goes
directly to s_eval.

---

## 3. Baseline B2 — Schema-Constrained LLM (single shot)

**File.** `paper/prompts/b2_schema.v1.txt`

**System prompt.**
```
You are an expert at drafting organizational rules. You produce charter clauses in a strict
JSON format with five slots: SCOPE (who/where), TRIGGER (when), NORM_BODY (what is required
or forbidden), EVIDENCE_POLICY (how violations are detected), and PROCEDURE (exception,
enforcement, appeal). Every slot must be filled. Output ONLY valid JSON; no prose.
```

**User template.**
```
Management goal:
{goal_name}

Description:
{goal_description}

Available roles: {roles}
Available scenes: {scenes}
Required actions to enforce: {required_actions}
Forbidden actions to prevent: {forbidden_actions}
Required evidence channels: {required_evidence}

Produce the JSON with this exact schema:
{{
  "scope": {{"roles": [string], "scenes": [string], "objects": [string]}},
  "trigger": {{"kind": "event"|"time"|"state", "description": string,
               "parameters": {{string: string}}}},
  "norm_body": {{"kind": "obligation"|"prohibition"|"mixed",
                 "required_actions": [string], "forbidden_actions": [string]}},
  "evidence_policy": {{"atoms": [string], "policy": "AND"|"OR"|"single"}},
  "procedure": {{"exceptions": [string], "enforcement": [string],
                 "appeals": [string], "parameters": {{string: string}}}}
}}

Use the available roles/scenes/actions verbatim where relevant.
```

**Decoding.** Anthropic tool-use forces JSON; OpenAI uses `response_format={"type":
"json_schema"}`.
**Post-processing.** JSON → AOG via `paper/baselines/build_from_dict.py` → NL via
`nl_renderer.render(aog)`.

---

## 4. Baseline B2-N — Schema + Best-of-N Rerank

**File.** `paper/prompts/b2_schema.v1.txt` (reused) + custom orchestration.

**Procedure.**
1. Generate **N=8** schema outputs by varying the temperature seed (`seed*100+i` for i=0..7),
   temperature=0.5 (slightly higher than baseline to encourage diversity).
2. Convert each output to AOG and compute `s_search.total`.
3. Return the AOG with the highest `s_search.total`. Tie-break by max `goal_alignment`.

**Token budget control.** N=8 implies 8 generation calls per run. If §5 main projects to
exceed $250, drop N to 6 (announced trim) or 4 (emergency trim). Trim point logged in
config and noted in paper.

**Why this baseline.** Tests "does M's win come from search or from access to the same
scorer for selection?" If B2-N matches M, our search machinery is overkill. If M still wins,
search structure (vs single-shot rerank) matters.

---

## 5. Baseline B2-R — Schema + Self-Refine with Rubric

**File.** `paper/prompts/b2_refine.v1.txt`

Three-call sequence per run:
1. **Initial schema** — same as B2 (file `b2_schema.v1.txt`).
2. **Critique call** — LLM reads its own NL clause + the rubric + the goal, and produces
   structured criticism.
3. **Revise call** — LLM produces a revised JSON given the criticism.

**Critique system prompt.**
```
You are an expert reviewer of organizational charter clauses. Read a clause and rate it on
five dimensions (each 1-5): specificity, executability, fluency, professional readability,
faithfulness. For each dimension scored ≤ 3, write a concrete revision suggestion. Output
strict JSON.
```

**Critique user template.**
```
Management goal: {goal_full_description}

Charter clause:
\"\"\"
{rendered_nl_clause}
\"\"\"

Rubric:
- specificity (1-5): are roles, actions, evidence, triggers concrete?
- executability (1-5): could a real organization verify and enforce this clause?
- fluency (1-5): is the prose well-formed?
- professional readability (1-5): would this pass legal/HR review?
- faithfulness (1-5): does the clause reflect the goal intent without distortion?

Output:
{{
  "scores": {{"specificity": int, "executability": int, "fluency": int,
              "professional_readability": int, "faithfulness": int}},
  "suggestions": [string]
}}
```

**Revise system prompt.**
```
You are an expert at drafting organizational rules. Given a charter clause draft, a critique,
and the original goal, produce a revised JSON in the same schema as the input. Address each
suggestion. Output ONLY valid JSON.
```

**Revise user template.**
```
Original goal: {goal_full_description}

Original draft (JSON):
{original_json}

Critique:
{critique_json}

Revise the draft to address the suggestions. Output JSON in this schema:
{{ ... same as B2 ... }}
```

**Decoding.** Tool-use enforced JSON for all three calls. Critique and revise at
temperature=0.3.

**Why this baseline.** Tests the strongest reasonable LLM workflow that exposes the LLM
to the same rubric the eval will use. If M still beats B2-R, we know the win isn't merely
"the LLM didn't see what was being measured."

---

## 6. Baseline B2-G — Schema + Grounding Prompt

**File.** `paper/prompts/b2_grounding.v1.txt`

Same as B2 but the user prompt is augmented with structured world summary.

**User template addition (appended after B2 prompt body).**
```

World primitives available (use only these):
- canonical actions: {world_actions[:30]}
- observables: {world_observables}
- evidence channels: {world_evidence_channels}
- scene categories: {world_scenes}

AI-town simulation summary (concrete grounding source):
- canonical actions with direct simulation support: {ai_town_direct_actions[:20]}
- room families: {ai_town_room_families}
- evidence channels active in simulation: {ai_town_evidence_channels}

When you fill the JSON, prefer entries from the lists above. Do not invent new actions,
evidence channels, or scenes. If a relevant entity is not in the lists, mark the corresponding
slot value with the prefix "UNGROUNDED:" so reviewers can audit.
```

**Why this baseline.** Tests "can grounding be achieved by prompting alone, without search
or AOG decomposition?" This is the cheapest grounding intervention; if it works, our method
is overengineered. If M still wins, structural decomposition matters beyond grounded
candidate strings.

---

## 7. LLM-Augmented Candidate Generator (used inside M, B3, B4)

**File.** `paper/prompts/llm_augmented_generator.v1.txt`

**System prompt.**
```
You generate candidate fillers for slots in an organizational charter clause. For each
requested slot, produce 3 distinct candidates that are concrete, executable, and grounded
in the provided world primitives. Each candidate must reference only roles, scenes, actions,
and evidence channels from the world model — do not invent new entities. Output strict JSON.
```

**User template.**
```
Atomic goal:
- name: {goal_name}
- description: {goal_description}
- roles: {roles}
- scenes: {scenes}
- required actions: {required_actions}
- forbidden actions: {forbidden_actions}
- required evidence: {required_evidence}

World primitives available:
- actions: {world_actions}
- observables: {world_observables}
- evidence channels: {world_evidence_channels}
- scenes: {world_scenes}

AI-town implementation summary:
- canonical actions with direct support: {ai_town_direct_actions}
- room families: {ai_town_room_families}
- evidence channels active: {ai_town_evidence_channels}

For each slot below, produce exactly 3 candidates. Each candidate has:
- "label" (≤ 10 words)
- "payloads" (1-4 short strings, each a concrete fact or rule fragment)
- "score_hint" in [0, 1]: your confidence that the candidate is grounded and helpful

Slots:
- TRIGGER (event, time, or state condition activating the rule)
- NORM_BODY (the obligation or prohibition itself)
- EVIDENCE_POLICY (atoms + AND/OR/single policy)
- EXCEPTION (legitimate non-compliance reasons)
- ENFORCEMENT (action on confirmed violation)
- APPEAL (challenge mechanism)

Output JSON:
{{
  "TRIGGER": [{{"label": ..., "payloads": [...], "score_hint": 0.0}}, ...],
  ... (one entry per slot above)
}}
```

**Decoding.** Tool-use enforced JSON.

**Post-processing.**
1. Parse JSON.
2. Convert each candidate to `SlotCandidate` with `source="llm_augmented"`,
   `score_hint` clipped to [0, 1].
3. **Grounding filter.** Drop any candidate whose payloads share no token with
   `world.actions ∪ world.observables ∪ world.evidence_channels ∪ world.scenes ∪
   world.roles ∪ ai_town_action_pool ∪ ai_town_room_family_names`. Tokenize on whitespace
   and underscores. Log filter rate per run.
4. Merge into existing `CandidateBundle` via `merge_bundles`.

If filter drops > 50% of candidates on a goal, log a warning. If median drop rate across
the dev set exceeds 50%, escalate to author — the prompt may need tightening.

---

## 8. Reverse Parser (B1 only)

**File.** `paper/prompts/reverse_parser.v1.txt`

Same as v1 of this prompt (no change from archived version). Used to convert B1's free-text
output into the schema for s_search computation. **NOTE**: B1's `s_eval` is computed
directly from the NL clause, not through the parser — so reverse-parser failures only
affect s_search reporting (which is a sanity-check appendix metric anyway).

**Validation.** On 5 dev goals, author manually checks 5 reverse-parsed clauses. If recall
< 80% on any slot, B1 is dropped from the paper. We have 8 other baselines.

---

## 9. Independent Rubric Evaluator `s_eval` (NEW in v2 — CRITICAL)

**File.** `paper/prompts/independent_rubric.v1.txt`

This is the headline evaluator. Lives in `paper/eval/independent_scorer.py`.

**System prompt.**
```
You are an expert evaluator of organizational charter clauses. Given a clause and a
management goal, score the clause on five dimensions (each 1-5):

- specificity: are roles, actions, evidence, and triggers concrete (5) or vague (1)?
- executability: could a real organization actually verify and enforce this clause given
  ordinary information channels (5), or does it require unspecified or impractical
  mechanisms (1)?
- fluency: is the prose grammatical, well-organized, and free of awkward phrasing (5) or
  poor (1)?
- professional readability: would this clause pass legal, HR, or compliance review (5),
  or would it be rewritten before adoption (1)?
- faithfulness: does the clause reflect the goal's intent without distortion or scope
  drift (5), or does it omit, exaggerate, or invent (1)?

You must score on each dimension independently. Output strict JSON. Provide a brief
rationale (≤ 80 words) explaining the lowest-scoring dimension.
```

**User template.**
```
Management goal:
{goal_full_description}

Charter clause:
\"\"\"
{rendered_nl_clause}
\"\"\"

Score this clause on the five dimensions. Output JSON:
{{"specificity": int, "executability": int, "fluency": int,
  "professional_readability": int, "faithfulness": int,
  "rationale": string}}
```

**Decoding.** `temperature=0.0`, tool-use JSON.

**`s_eval.mean`** = arithmetic mean of the five 1-5 scores. Reported in [1, 5].

### 9.1 Independence validation (D2 dev check)

Before main runs:
1. Run M, B1, B2 on the 16 dev goals (3 seeds = 48 runs).
2. Compute `s_search.total` and `s_eval.mean` for each.
3. Compute Spearman ρ across the 48 (s_search, s_eval) pairs.
4. **Acceptance: ρ ≤ 0.85.**

If ρ > 0.85, the rubric is too aligned with the search scorer. **Action**: revise the
rubric to add a stronger linguistic dimension (e.g., split fluency into "grammar" and
"discourse cohesion"), or drop a dimension that overlaps too much with `s_search`'s
`compatibility` component. Bump rubric to v2 and re-validate. Cost: ~0.5 day.

### 9.2 Why this is independent

`s_search` is *symbolic*: it counts payload matches against world primitives. It cannot
optimize for fluency, grammatical well-formedness, or professional readability. M's search
operates over discrete slot replacements; it can produce valid AOGs that render to awkward
prose. So if M wins on `s_eval`, that win is partly attributable to the candidate
generators producing readable payloads, not just symbolic-match-rich payloads. This is the
mechanism by which `s_eval` can disagree with `s_search`.

---

## 10. LLM-Judge Evaluation (300 pairs)

### 10.1 Sampling

300 (goal, NL_clause) pairs uniformly stratified across 9 methods (~33 each, M oversampled
by 1). Within each method, sample uniformly across (goal, seed). Strip method tags from
the JSON before judging.

### 10.2 Judge prompt

**File.** `paper/prompts/judge.v1.txt`

**System prompt** — same as `independent_rubric.v1` system prompt + instruction:
```
You are evaluating clauses BLINDLY. The clause's source method has been stripped. Score
on the clause's merits alone. Use the same five-dimension rubric.
```

**User template** — same as independent rubric.

### 10.3 Procedure
- Run with **Claude Opus 4.7** (judge A) and **GPT-4o** (judge B) independently.
- Per dimension, average the two judges → `s_judge.dim`. Mean of 5 dims = `s_judge.mean`.
- Inter-judge agreement: Cohen's κ on overall ≥ 4 (binarized); also report Spearman ρ.

### 10.4 Acceptance thresholds

| Metric | Acceptable | If below |
|---|---|---|
| κ(Opus, GPT-4o) on overall | ≥ 0.50 | Disclose disagreement; report mean anyway. |
| ρ(s_eval, s_judge) | ≥ 0.50 | Discuss as evidence rubric is noisy. |

---

## 11. Author Blind Eval (100 pairs, BEFORE LLM judges)

### 11.1 Sampling
100 pairs stratified across methods (~11-12 each, M oversampled by 1). Same blinding —
method tags stripped, file paths anonymized.

### 11.2 Schedule
- **D9**: 50 pairs (~75 minutes split across 2 sessions, max 30 min each).
- **D10**: 50 pairs (~75 minutes).
- **D11 morning**: deliver author scores to Claude **before** LLM-judge eval starts.

This temporal ordering is critical: the author's scores cannot be anchored on judge
results because the judges haven't run yet.

### 11.3 Rubric
Same 5-dimension rubric as `s_eval` and `s_judge`. Author scores 1-5 per dimension.

### 11.4 Procedure
1. Each pair displayed as: goal description (top), NL clause (bottom), 5 sliders.
2. Pairs presented in randomized order (different per session) to break drift.
3. ≤ 90 sec per pair.
4. Optional rationale field for any score ≥ 4 or ≤ 2.
5. Tool: simple CLI in `paper/eval/author_eval.py`.

### 11.5 Acceptance thresholds

| Metric | Acceptable | If below |
|---|---|---|
| κ(author, judge consensus) on overall | ≥ 0.40 | Headline metric becomes author + s_eval; LLM-judge is supplementary in main table. |
| MAD per dim (author vs s_eval) | ≤ 0.8 (on 1-5 scale) | Disclose; rubric drift between LLM and human likely. |
| Spearman ρ (author overall vs s_eval.mean) | ≥ 0.50 | Disclose; treat s_eval as rougher proxy. |

---

## 12. Reference Drafting Protocol (50 clauses)

### 12.1 Procedure
1. **D2 morning** (Claude): For each of 50 sampled goals, draft 1-2 NL candidate clauses by:
   - Loading the existing `seed_templates.json` for the goal's category.
   - Filling in roles/scenes/actions from the goal.
   - Hand-rewriting into coherent professional prose (~80-150 words).
   - Targeting the 5-dim rubric (fluent, specific, executable, faithful, professional).
2. **D2 evening + D3 morning** (Author): Reviews in batches of 10. For each:
   - Approve as-is, OR
   - Edit and approve, OR
   - Reject (Claude redrafts).
3. Final references stored in `data/references_v1.jsonl` with author signoff per entry.

### 12.2 Quality bar
A reference is acceptable if:
- All slots filled with grounded content (no hallucinated roles/actions).
- Procedural complete (exception, enforcement, appeal all present).
- Reads as professional prose.
- Specific enough to be auditable.
- ~80-200 words.

If author rejects > 5 from a batch of 10, drafting prompt needs revision.

### 12.3 Sampling
50 goals randomly stratified across the 7 non-OOD scene families (~7 per family).

---

## 13. Statistical Tests

### 13.1 Paired bootstrap

For each baseline B vs M on `s_eval.mean`:
1. Pair at (goal, seed) level. 92 × 3 = 276 paired observations per method.
2. 1000 resamples with replacement at (goal, seed) level.
3. For each: compute mean(M) − mean(B).
4. Two-sided p = 2 × min(P(Δ ≥ 0), P(Δ ≤ 0)).
5. Bonferroni-correct across 8 comparisons: report min(1, p × 8).

Significance threshold post-correction: **p < 0.01**. Effect size: **Cohen's d_z** (paired
d), reported alongside.

Same protocol for `s_judge.mean` and `s_human.mean` (when sample size permits).

### 13.2 Per-dimension analysis

For each of the 5 rubric dimensions, mean ± 95% bootstrap CI per method. Used in radar
plot (Figure 4 of paper).

### 13.3 Independence correlations

- Spearman ρ(s_search.total, s_eval.mean) over all main-experiment runs (~7,500 pairs).
- Spearman ρ(s_search.total, s_human.mean) over the 100 author-eval pairs.
- Cohen's κ(author, Opus), κ(author, GPT-4o), κ(Opus, GPT-4o) on overall ≥ 4 binarized.

### 13.4 Sensitivity hypothesis test

H_sens (from EXPERIMENT_DESIGN §7.3): pre-registered. Test:
1. Δ_TRIGGER ≥ 0.30 and Δ_EVIDENCE ≥ 0.30 (one-sided bootstrap, p < 0.05 each).
2. Δ_PROCEDURE ≤ 0.10 (one-sided bootstrap, p < 0.05).
3. Ranking Δ_TRIGGER > Δ_EVIDENCE > Δ_NORM_BODY > Δ_SCOPE > Δ_PROCEDURE preserved in ≥ 6/7
   non-OOD scene families.

---

## 14. Cost Tracking & Logging

### 14.1 Per-call log

`paper/runs/cost.sqlite`:
```sql
CREATE TABLE calls (
    id INTEGER PRIMARY KEY,
    timestamp TEXT,
    experiment TEXT,
    method TEXT,
    goal_id TEXT,
    seed INTEGER,
    model TEXT,
    prompt_version TEXT,
    role TEXT,           -- "generator", "rubric_eval", "judge_opus", "judge_gpt4o", "reverse_parser", "critique", "revise"
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost_usd REAL,
    latency_ms INTEGER,
    status TEXT,
    error TEXT
);
```

### 14.2 Daily report

`paper/utils/cost_report.py` rolls up: total spent, by experiment, by role, by day.
**Run every morning during D2-D14.**

### 14.3 Hard caps

| Cumulative spend | Action |
|---|---|
| $200 | Flag author; review trim list. |
| $300 | Trim B2-N from N=8 → N=6; defer §7.2 perturbed-world sensitivity to appendix only. |
| $350 | Trim B2-N to N=4. Stop §8 perturbed-world if not started. |
| $400 | **Stop**. Full re-plan with author. |

---

## 15. Run Output Format

`paper/runs/{experiment}/{method}_{goal_id}_{seed}.json`:

```json
{
  "experiment": "main",
  "method": "M",
  "goal_id": "att-shift-checkin-001",
  "seed": 23,
  "world_seed": "world_v1",
  "config_version": "main.v2",
  "prompt_versions": {"llm_augmented_generator": "v1", "...": "..."},
  "started_at": "...",
  "finished_at": "...",
  "wall_clock_s": 51.2,
  "tokens": {"generator_in": 3210, "generator_out": 1502,
             "rubric_in": 2400, "rubric_out": 480},
  "cost_usd": 0.041,
  "aog": { ... CharterAOG serialized ... },
  "nl_clause": "...",
  "s_search": {
    "total": 0.812, "goal_alignment": 0.95, "world_grounding": 0.78,
    "executability": 0.85, "procedural": 1.0, "value_alignment": 0.72,
    "compatibility": 0.80, "real_data_grounding": 0.74,
    "hard_constraints_ok": true, "violations": []
  },
  "s_eval": {
    "specificity": 4, "executability": 4, "fluency": 5,
    "professional_readability": 4, "faithfulness": 4,
    "mean": 4.2, "rationale": "..."
  },
  "bleurt_20": 0.62,            // null if not in reference subset
  "bertscore_f1": 0.84,         // null if not in reference subset
  "search_trace": [...],         // null for non-search methods
  "filter_stats": {"llm_candidates_kept": 14, "llm_candidates_dropped": 4}
}
```

All paper tables are computed by `paper/analysis/compile_tables.py` from these JSONs.

---

## 16. What Codex Must Build (D2-D4 sprint)

In strict order. Each item must be done before next.

1. **`paper/utils/llm_client.py`** — unified Anthropic + OpenAI client with retry,
   tool-use JSON, cost tracking hook, prompt-version logging. ~150 LOC.
2. **`paper/utils/cost_tracker.py`** + `cost_report.py` — SQLite logger, daily roll-up. ~80 LOC.
3. **`paper/data/extend_goal_library.py`** — extends 20 → 120 goals using existing
   schema; runs `tests/test_atomic_goal_library.py` after every batch. ~100 LOC.
4. **`paper/data/perturb_world.py`** — drops rooms/resources to make `world_v1_perturbed`.
   ~50 LOC.
5. **`paper/eval/independent_scorer.py`** — implements `s_eval` rubric scorer. ~80 LOC.
6. **D2 dev validation** — run 16 dev goals × 3 methods × 3 seeds; check ρ(s_search,
   s_eval) ≤ 0.85. **Block on this** before main runs.
7. **`paper/baselines/b1_vanilla.py`** — calls B1, returns NL.
8. **`paper/baselines/b2_schema.py`** — calls B2, builds AOG, renders NL.
9. **`paper/baselines/b2_n.py`** — wraps B2 with best-of-N=8 rerank using s_search.
10. **`paper/baselines/b2_refine.py`** — schema → critique → revise sequence.
11. **`paper/baselines/b2_grounding.py`** — schema with grounding-injected prompt.
12. **`paper/baselines/reverse_parser.py`** — for B1's s_search reporting.
13. **`paper/generators/llm_augmented.py`** — for M, B3, B4. Apply grounding filter.
14. **`paper/run_search.py`** — runs M / B3 / B4 / B5 with ablation flags. Subclass
    `AOGSearch`.
15. **`paper/run_all.py`** — top-level orchestrator. Reads `paper/configs/main.yaml`,
    expands grid, dispatches runs, writes JSON. Idempotent (skips runs whose JSON
    already exists). Cost tracker hooks.
16. **`paper/eval/author_eval.py`** — CLI for blind author eval. Stratified sampler,
    randomized presentation, slider input, JSON output.
17. **`paper/judge/run_judge.py`** — applies judge prompt to sampled pairs, dual-judge
    consensus.
18. **`paper/eval/refs_drafting_workflow.py`** — Claude-runs, drafts 50 references,
    saves to `data/references_v1.jsonl`. Author reviews via simple CLI.
19. **`paper/analysis/compile_tables.py`** — reads all run JSONs, produces every paper
    table and figure data.

After (1)-(6), codex must pause and **submit ρ check + cost-tracker dry-run to author**
before proceeding to (7)+.

---

## 17. Open Items Codex Must Flag (not guess)

1. **ρ(s_search, s_eval) > 0.85 on dev**: rubric needs revision. Pause, surface to author.
2. **LLM-aug grounding filter median > 50%**: prompt likely too lax. Pause, surface.
3. **Reverse-parser slot recall < 80% on dev**: B1 is dropped from paper. Pause, surface.
4. **Reference drafting rejection rate > 50% in any batch**: drafting prompt needs
   revision. Pause, surface.
5. **Per-experiment projected cost > $80**: pause before starting that experiment, surface.
6. **Author eval κ vs judge < 0.40**: do not silently downplay; surface honestly.

These are the points where guessing wrong wastes 1+ day of compute. **Always pause and ask.**
