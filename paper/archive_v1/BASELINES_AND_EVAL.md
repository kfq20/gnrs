# Baselines & Evaluation Protocol

This document specifies the prompts, parameters, and evaluation protocol with enough
precision that a reviewer (or future-you) could rerun any cell from scratch. Every prompt
is versioned. Any change to a prompt requires bumping the version and re-running affected
cells.

> **Rule.** All prompts live as text files in `paper/prompts/<name>.v<n>.txt`. The codepath
> reads the latest version unless `--prompt-version` is set. Configs record which version
> ran for each experiment.

---

## 1. Generation Hyperparameters (frozen across all baselines)

| Param | Value | Notes |
|---|---|---|
| temperature | 0.3 | Same for all methods to control for stochasticity. Seeded RNG controls remaining randomness. |
| max_tokens | 2048 | Sufficient for the longest expected output (~1500 tokens). |
| top_p | default | API default. |
| stop sequences | none | We rely on JSON parsing or end-of-text. |
| retry policy | 3 attempts on any HTTP error or JSON parse failure; exponential backoff (1s, 4s, 16s) | Implemented in `paper/utils/llm_client.py`. Failures after 3 retries: log and mark run as `error`; do **not** silently skip. |
| seed | passed via `extra_body={"seed": <seed>}` for OpenAI; for Anthropic, we set the random seed in our LLM-aug generator wrapper since Anthropic doesn't honor a generation seed | document this asymmetry honestly in the paper. |

**For Anthropic models** (no native seed support): we still report 3 seeds because (i) the
candidate-generation calls happen once per run and downstream search uses its own RNG, and
(ii) any LLM stochasticity at generation time is orthogonal to our search seed. We
acknowledge this in §5.5 of the paper.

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

**Post-processing.** Output is parsed into an AOG via the **reverse-parser** (§5).

**Why this prompt.** It mirrors how a non-technical user would prompt an LLM. We
deliberately do *not* mention slots or AOG concepts — that's what B2 tests.

---

## 3. Baseline B2 — Schema-Constrained LLM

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
  "scope": {{
    "roles": [string],
    "scenes": [string],
    "objects": [string]
  }},
  "trigger": {{
    "kind": "event" | "time" | "state",
    "description": string,
    "parameters": {{string: string}}
  }},
  "norm_body": {{
    "kind": "obligation" | "prohibition" | "mixed",
    "required_actions": [string],
    "forbidden_actions": [string]
  }},
  "evidence_policy": {{
    "atoms": [string],
    "policy": "AND" | "OR" | "single"
  }},
  "procedure": {{
    "exceptions": [string],
    "enforcement": [string],
    "appeals": [string],
    "parameters": {{string: string}}
  }}
}}

Use the available roles/scenes/actions verbatim where relevant.
```

**Decoding.** We use Anthropic's tool-use mechanism to enforce JSON: define a tool with the
above schema and use `tool_choice` to force the tool. For GPT-4o we use
`response_format={"type": "json_schema"}`. This guarantees parseable output.

**Post-processing.** Direct mapping from JSON to `CharterAOG` via
`paper/baselines/build_from_dict.py` (codex builds). Each JSON slot becomes the
corresponding `SlotCandidate` and is then assembled with `AOGAssembler`. **No search.**

**Why this prompt.** Tests whether LLMs given the same template can match the search
method. This is the strongest LLM baseline.

---

## 4. LLM-Augmented Candidate Generator (used inside M, B3, B4)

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

For each of the following slots, produce exactly 3 candidates. Each candidate has a
"label" (≤ 10 words), "payloads" (1–4 short strings, each a concrete fact or rule fragment),
and a self-rated "score_hint" in [0, 1] reflecting your confidence the candidate is grounded
and helpful for this goal.

Slots to fill:
- TRIGGER (event or time or state condition that activates the rule)
- NORM_BODY (the obligation or prohibition itself)
- EVIDENCE_POLICY (how violations are detected; specify atoms and AND/OR/single policy)
- EXCEPTION (legitimate reasons for non-compliance)
- ENFORCEMENT (what happens when violation is confirmed)
- APPEAL (how the accused can challenge the judgment)

Output JSON:
{{
  "TRIGGER": [{{"label": ..., "payloads": [...], "score_hint": 0.0}}, ...],
  "NORM_BODY": [...],
  "EVIDENCE_POLICY": [...],
  "EXCEPTION": [...],
  "ENFORCEMENT": [...],
  "APPEAL": [...]
}}
```

**Decoding.** Tool-use enforced JSON.

**Post-processing.**
1. Parse JSON.
2. For each candidate: convert into `SlotCandidate` with `source="llm_augmented"`,
   `score_hint` clipped to [0, 1].
3. **Grounding filter** (added per Risk §11): drop any candidate whose payloads contain
   no overlap with `world.actions ∪ world.observables ∪ world.evidence_channels ∪
   world.scenes ∪ world.roles ∪ ai_town_action_pool`. Log filter rate per run.
4. Merge into the existing `CandidateBundle` via `merge_bundles`.

**Why this prompt.** Gives the LLM full context (goal + world + AI-town summary) so its
candidates can be grounded. The 3-candidate output gives the search room to vary.

---

## 5. Reverse Parser (used to score B1 outputs)

**File.** `paper/prompts/reverse_parser.v1.txt`

**System prompt.**
```
You extract structured slot fillers from a free-text charter clause. Read the clause and
identify what fills each slot: SCOPE, TRIGGER, NORM_BODY, EVIDENCE_POLICY, PROCEDURE
(exception, enforcement, appeal). Be faithful — do not add information not in the text.
Output strict JSON in the same schema as B2.
```

**User template.**
```
Atomic goal context (for reference; do not add info from this):
- name: {goal_name}
- roles available: {roles}
- scenes available: {scenes}

Free-text clause:
\"\"\"
{clause_text}
\"\"\"

Extract the slots into the JSON schema below. If a slot is genuinely absent from the text,
output an empty list/object for that slot — do not invent content.

{{ ... same schema as B2 ... }}
```

**Decoding.** Tool-use enforced JSON.

**Validation step.** On the dev split (10 goals), the author manually checks 10 reverse-
parsed clauses and reports parsing accuracy (slot recall, slot-payload faithfulness). If
recall < 80% on any slot, we either improve the parser prompt (and bump version) or note
B1 as "best-effort comparison" in the paper.

---

## 6. LLM-as-Judge Evaluation (§7 of EXPERIMENT_DESIGN)

### 6.1 Sampling 200 pairs

200 (goal, AOG) pairs uniformly stratified:
- 6 methods (B1–B5, M)
- 40 test goals
- 3 seeds
- → 720 total runs; sample 200 stratified by method (35 per method, with method M getting
  the extra 5 to oversample our system slightly).

For each sampled run, render the AOG to NL via `nl_renderer.py` (existing in src/) and
construct a judge prompt.

### 6.2 Judge prompt

**File.** `paper/prompts/judge.v1.txt`

**System prompt.**
```
You evaluate organizational charter clauses against a management goal. You give scores from
1 to 5 on four dimensions:

- SPECIFICITY: are roles, actions, evidence, and triggers concrete (5) or vague (1)?
- EXECUTABILITY: could a real organization actually verify and enforce this clause given
  ordinary information channels (5), or does it require unspecified or impractical
  mechanisms (1)?
- VALUE-ALIGNMENT: does the clause respect the value priorities implied by the goal (e.g.,
  fairness vs efficiency vs autonomy)? 5 = aligned, 1 = misaligned.
- OVERALL: holistic quality, considering all of the above and clause coherence. 5 = ready
  to adopt, 1 = unusable.

Output strict JSON: {"specificity": int, "executability": int, "value_alignment": int,
"overall": int, "rationale": string (≤ 100 words)}.

Do not infer the method that produced this clause. Score on the clause's merits alone.
```

**User template.**
```
Management goal:
{goal_full_description}

Charter clause:
\"\"\"
{rendered_clause}
\"\"\"

Score this clause on the four dimensions.
```

**Decoding.** temperature 0.0 (deterministic), max_tokens 512, tool-use JSON.

### 6.3 Per-pair processing
- Run with Claude Opus 4.7 → record scores.
- Run with GPT-4o → record scores.
- Mean each dimension across the two judges (call this *consensus_score*).
- Compute Cohen's κ between the two judges (binarize at ≥ 4 = "good"); report.

### 6.4 Author spot-check

The author manually scores 50 of the 200 pairs (stratified across methods — ~8 per method).
Use the same rubric. We report:
- Cohen's κ between author and Opus
- Cohen's κ between author and GPT-4o
- Mean absolute difference (MAD) per dimension
- Spearman ρ between author overall score and consensus_score

**Author guidelines for spot-check.**
1. Score *blind* — file paths and method tags are stripped before review.
2. Score in randomized order to avoid drift.
3. Take ≤ 90 seconds per pair to keep the workload realistic (~75 minutes for 50 pairs).
4. Record rationale for any score ≥ 4 or ≤ 2 in 1–2 lines.

### 6.5 Acceptable thresholds

| Metric | Acceptable | If below |
|---|---|---|
| Author–LLM κ (overall) | ≥ 0.40 | Report LLM-judge as proxy only; lean on automatic score |
| Spearman ρ (auto vs judge consensus) | ≥ 0.50 | Note that auto score is an internal metric not directly tied to judge quality; discuss in limitations |
| Inter-judge κ (Opus vs GPT-4o) | ≥ 0.50 | Use mean anyway but report low agreement transparently |

---

## 7. Statistical Tests (§3.4 of EXPERIMENT_DESIGN)

### 7.1 Paired bootstrap

For each baseline B vs M:
1. Treat (goal, seed) as the pairing unit. 40 × 3 = 120 paired observations per method.
2. Resample 1000 times with replacement at the (goal, seed) level.
3. For each resample compute mean(M.total) − mean(B.total).
4. Two-sided p-value = 2 × min(fraction ≥ 0, fraction ≤ 0).
5. Bonferroni correction: report `min(1, p × 5)` since we run 5 comparisons.

We claim significance only at corrected p < 0.01.

### 7.2 Effect size

Report Cohen's d_z (paired d) alongside p-values. d_z < 0.2 → trivial; 0.2–0.5 → small;
0.5–0.8 → medium; > 0.8 → large.

### 7.3 Per-component analysis

For each of the 7 score components, compute mean ± 95% CI. Use the same paired bootstrap.
This populates the radar plot in Figure 4 of the paper.

---

## 8. Cost Tracking & Logging

### 8.1 Per-call log (SQLite at `paper/runs/cost.sqlite`)

Schema:
```sql
CREATE TABLE calls (
    id INTEGER PRIMARY KEY,
    timestamp TEXT,
    experiment TEXT,    -- e.g. "main_b2", "ablation_a1", "judge_opus"
    method TEXT,
    goal_id TEXT,
    seed INTEGER,
    model TEXT,
    prompt_version TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost_usd REAL,
    latency_ms INTEGER,
    status TEXT,        -- "ok", "retry", "error"
    error TEXT
);
```

### 8.2 Daily report

`paper/utils/cost_report.py` prints a daily roll-up: total cost so far, cost by experiment
group, projected cost to completion. **Run this every morning** during the 14-day cycle.

### 8.3 Hard cap

If cumulative cost exceeds **$200**, stop and re-plan with the author. Do not silently keep
spending.

---

## 9. Run Output Format

Every run writes one JSON file at `paper/runs/{experiment}/{method}_{goal_id}_{seed}.json`:

```json
{
  "experiment": "main",
  "method": "M",
  "goal_id": "att-shift-checkin-001",
  "seed": 23,
  "config_version": "main.v1",
  "prompt_versions": {"llm_augmented_generator": "v1", "...": "..."},
  "started_at": "2026-05-09T10:23:11Z",
  "finished_at": "2026-05-09T10:24:02Z",
  "wall_clock_s": 51.2,
  "tokens": {"input": 3210, "output": 1502},
  "cost_usd": 0.032,
  "score": {
    "total": 0.812,
    "goal_alignment": 0.95,
    "world_grounding": 0.78,
    "executability": 0.85,
    "procedural": 1.0,
    "value_alignment": 0.72,
    "compatibility": 0.80,
    "real_data_grounding": 0.74,
    "hard_constraints_ok": true,
    "violations": []
  },
  "aog": { ... CharterAOG serialized ... },
  "search_trace": [ ... if applicable ... ],
  "filter_stats": {"llm_candidates_kept": 14, "llm_candidates_dropped": 4}
}
```

These are the canonical results. All tables in the paper are computed from these JSON files
by `paper/analysis/compile_tables.py`.

---

## 10. What codex Must Build (D2–D3 sprint)

In order. Each item is a discrete task to complete before moving on.

1. `paper/utils/llm_client.py` — unified Anthropic + OpenAI client with retry, cost
   tracking, prompt-version logging.
2. `paper/utils/cost_tracker.py` + `cost_report.py` — SQLite logger and daily report.
3. `paper/baselines/b1_vanilla.py` — calls B1 prompt, returns raw text.
4. `paper/baselines/b2_schema.py` — calls B2 prompt, returns parsed JSON, builds AOG.
5. `paper/baselines/reverse_parser.py` — applies reverse-parser to B1 text.
6. `paper/generators/llm_augmented.py` — implements `CandidateGenerator` protocol; called
   inside M, B3, B4 pipelines.
7. `paper/run_search.py` — runs M / B3 / B4 / B5 with appropriate flags. Subclasses
   `AOGSearch` to support ablations.
8. `paper/run_all.py` — top-level orchestrator. Reads `configs/main.yaml`, expands the grid,
   dispatches runs, writes JSON outputs. Idempotent (skips runs that already have output).
9. `paper/analysis/compile_tables.py` — reads all `paper/runs/**/*.json`, produces the
   tables and figures.
10. `paper/judge/run_judge.py` — applies judge prompt to sampled pairs, records scores.

After (1)–(7), run a single end-to-end sanity test on 1 dev goal to confirm everything
wires up. Only then start the main grid.

---

## 11. Open Questions for Author (codex flags during build)

These are the points where codex should pause and ask rather than guess:

1. Reverse-parser quality on dev — if accuracy is borderline, should we drop B1 entirely?
2. LLM-aug grounding-filter rate — if > 50% of candidates are filtered out, should we
   relax the filter or change the prompt?
3. Sensitivity analysis distractor pool — if a slot type has < 30 distractor candidates
   across the 50 goals, the random replacement may be too predictable. Document and consider
   synthetic distractors.
4. Cost overrun — if any single experiment cell projects to exceed $50, flag before
   running.
