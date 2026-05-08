# D2 Fixup Brief — for codex

After the first build pass, the author audited the deliverables and identified four
fix-up tasks that **must** be completed before the dev-gate run produces decision-grade
data. Do these in order. Pause and ask the author if any item is unclear or hits an
unexpected blocker — do not silently substitute.

---

## Fix 1 — Rewrite all 8 prompt files to full v2 content (HIGHEST PRIORITY)

**Problem.** Current prompt files at `paper/prompts/*.txt` are 2-4 lines each. The actual
prompt content is hard-coded in the Python files (e.g., `eval/independent_scorer.py:48`
inlines the user template). This breaks prompt versioning: when we bump v1→v2 of a prompt,
nothing useful changes if the prompt file is empty.

**What to do.** Rewrite each of the 8 prompt files with the **full** content I specified
in `paper/BASELINES_AND_EVAL.md`. Both the system prompt and the user template go in the
prompt file, separated by a marker. Use this format:

```
# === SYSTEM ===
You are an expert at drafting organizational rules and charter clauses. ...

# === USER ===
Management goal:
{goal_name}

Description:
{goal_description}
...
```

Then update `paper/baselines/prompting.py` to expose two helpers:

```python
def load_prompt_pair(name: str) -> tuple[str, str]:
    """Returns (system_prompt, user_template). Splits on the markers above."""

def render_user(name: str, **kwargs) -> str:
    """Loads user template and substitutes {kwargs}."""
```

Then refactor every place that hard-codes user templates to call these helpers:
- `eval/independent_scorer.py` — uses `independent_rubric.v1.txt`
- `baselines/b1_vanilla.py` — uses `b1_vanilla.v1.txt`
- `baselines/b2_schema.py` — uses `b2_schema.v1.txt`
- `baselines/b2_grounding.py` — uses `b2_grounding.v1.txt`
- `baselines/b2_n.py` — reuses `b2_schema.v1.txt`
- `baselines/b2_refine.py` — uses `b2_refine.v1.txt` (multi-stage; see below)
- `baselines/reverse_parser.py` — uses `reverse_parser.v1.txt`
- `generators/llm_augmented.py` — uses `llm_augmented_generator.v1.txt`
- `judge/run_judge.py` — uses `judge.v1.txt`

### Source content per prompt

For each of the 8 prompt files, copy the exact text from `paper/BASELINES_AND_EVAL.md`:

| Prompt file | Source section in `BASELINES_AND_EVAL.md` |
|---|---|
| `b1_vanilla.v1.txt` | §2 (System + User) |
| `b2_schema.v1.txt` | §3 (System + User, includes the full JSON schema spec) |
| `b2_grounding.v1.txt` | §6 (System from §3 + augmented User template with world summary) |
| `b2_refine.v1.txt` | §5 — note this is **multi-stage**: include all 3 stages (initial / critique / revise) separated by additional markers `# === CRITIQUE_SYSTEM ===`, `# === CRITIQUE_USER ===`, `# === REVISE_SYSTEM ===`, `# === REVISE_USER ===` |
| `llm_augmented_generator.v1.txt` | §7 (System + User with full slot list, score_hint definition, world primitives placeholders) |
| `reverse_parser.v1.txt` | §8 + §5 of v1 archive |
| `independent_rubric.v1.txt` | §9 (System with full 5-dim anchors + User template) |
| `judge.v1.txt` | §10 (System with blind-evaluation instruction + User template) |

**Critical**: the `independent_rubric.v1.txt` system prompt **must include 1-5 anchors per
dimension** (not just dimension names). Without anchors LLMs vary wildly across calls.

**Validation after rewrite.** Run `python -m paper.run_all --experiment dev --limit-goals 1
--seeds 17 --methods M --dry-run` and verify:
- The dry-run output is unchanged (the dry-run path should still work).
- `paper/runs/dev/M_GNRS-XXX_17.json` has the expected fields.

Then run a single real call: `python -m paper.run_all --experiment dev --limit-goals 1
--seeds 17 --methods B2`. The B2 schema output should be valid JSON conforming to the full
schema (scope/trigger/norm_body/evidence_policy/procedure with all sub-fields).

---

## Fix 2 — `dev_validation.py`: change pass criterion to require minimum sample size

**Problem.** Current logic accepts `passes=true` when ρ=0 with n=3 because the threshold
ρ ≤ 0.85 is technically satisfied. This is statistical noise, not a passing gate.

**What to do.** Edit `paper/eval/dev_validation.py::validate()`:

```python
def validate(root: Path, threshold: float = 0.85,
             min_runs: int = 48) -> dict[str, Any]:
    pairs = collect_pairs(root)
    n = len(pairs)
    rho = spearman([row["s_search_total"] for row in pairs],
                   [row["s_eval_mean"] for row in pairs])
    if n < min_runs:
        verdict = "inconclusive"
        passes = False
        note = f"need at least {min_runs} runs for a meaningful rho; have {n}"
    elif rho is None:
        verdict = "inconclusive"
        passes = False
        note = "rho is None (one metric is constant or insufficient variance)"
    elif rho > threshold:
        verdict = "fail"
        passes = False
        note = f"rho={rho:.3f} > {threshold}; rubric is too aligned with s_search"
    else:
        verdict = "pass"
        passes = True
        note = f"rho={rho:.3f} <= {threshold}"
    return {
        "runs": n,
        "rho_s_search_s_eval": rho,
        "threshold": threshold,
        "min_runs": min_runs,
        "verdict": verdict,
        "passes": passes,
        "note": note,
    }
```

Default `min_runs=48` (16 goals × 3 methods × 1 seed minimum). For our actual gate we
will hit 96 (2 seeds), comfortable margin.

---

## Fix 3 — Revert goal library to 116 total (crisis_response = 18)

**Problem.** Author's design said 116 total (18 crisis); codex bumped to 120 / 22 crisis to
match an arithmetic mistake the author made. Author confirms the design intent: keep
crisis_response at 18 and total at 116. Crisis_response inflates safety values and would
otherwise dominate the sensitivity analysis.

**What to do.** Edit `paper/data/extend_goal_library.py`:

```python
TARGET_SCENE_FAMILIES = {
    "service_coordination": 16,
    "public_order_and_patrol": 16,
    "commerce_and_exchange": 14,
    "residence_and_rest": 14,
    "labor_and_production": 14,
    "education_and_play": 12,
    "open_space_navigation": 12,    # OOD held-out
    "crisis_response": 18,
}
TARGET_CATEGORIES = {
    "attendance": 29,
    "property": 29,
    "task_execution": 29,
    "mixed": 29,
}
# Total = 116 = 29*4
```

Update the docstring at the top to remove the "preserved required total 120" comment.

Re-run the generator: `python -m paper.data.extend_goal_library`. Verify in the printout
that scene-family and category counts match. Update `paper/configs/main.yaml::dev.max_goals`
if needed (still 16) and confirm split logic in `paper/common.py::split_goal_rows` produces
the expected sizes:
- dev: 16 (2 per non-OOD family)
- test: 88 (the rest of non-OOD: 116 − 12 OOD − 16 dev = 88)
- OOD: 12

If `split_goal_rows` hard-codes 92 anywhere, fix it and re-run any downstream tests.

---

## Fix 4 — Judge model assignment

**Problem.** `paper/configs/main.yaml` currently has `judge_model_a: gpt-4o-mini` and
`judge_model_b: gpt-4o-mini` (same model twice). Author confirms relay supports gpt-4o and
gpt-5.1. We use these as judges A and B.

**What to do.** Edit `paper/configs/main.yaml`:

```yaml
"judge_model_a": "gpt-4o",
"judge_model_b": "gpt-5.1",
```

Verify `paper/judge/run_judge.py` reads these from config and routes correctly. If it has
hard-coded model names, fix.

Also confirm `cost_tracker.MODEL_PRICES_PER_MILLION` has prices for both models. If
`gpt-5.1` price is a guess, surface to author with a comment in the config; we don't want
to blow budget on a price guess.

---

## Fix 5 — Run dev gate at 96 runs

After Fixes 1-4 land, run the gate:

```bash
python -m paper.run_all --experiment dev \
    --methods M,B1,B2 \
    --seeds 17,23 \
    --model gpt-4o-mini
```

Then:
```bash
python -m paper.eval.dev_validation --runs paper/runs/dev
```

Expected `n = 16 × 3 × 2 = 96`. Report:
- ρ(s_search, s_eval) and verdict (pass / fail / inconclusive)
- `s_eval.mean` per method (do M, B1, B2 differ as expected?)
- `hard_ok_rate` per method (currently 0% on n=1 — investigate why if still 0% at n=96)
- Total cost

**Crucial reporting.** If `s_eval(M) < s_eval(B1)` after 96 runs, **stop and surface
to author before any further work**. This is C1-failure signal and we need to debug
either (a) the NL renderer (M's output is mechanical), (b) the rubric (it overweights
fluency), or (c) the rubric prompt (anchors are wrong). Author must triage before
spending more budget.

If `hard_ok_rate(M) = 0` at n=96, also stop — something is wrong with M's pipeline
because the search should be hitting hard constraints by design.

---

## Definition of Done for D2 Fixup

- [ ] All 8 prompt files contain full system + user templates with markers.
- [ ] `prompting.py` has `load_prompt_pair` and `render_user` helpers; all callers
      updated.
- [ ] `dev_validation.py` returns `verdict` ∈ {pass, fail, inconclusive} based on n and ρ.
- [ ] Goal library has exactly 116 goals: 18 crisis, 12 OOD, 88 test+dev split correctly.
- [ ] `main.yaml` has `judge_model_a=gpt-4o`, `judge_model_b=gpt-5.1`.
- [ ] Cost-tracker prices include gpt-4o and gpt-5.1 (gpt-5.1 flagged as guess if not
      published).
- [ ] Dev-gate run completes 96 cells; cost-tracker reports total spent.
- [ ] `dev_validation.json` has `verdict` and `runs >= 48`.
- [ ] If C1-failure or hard-ok-zero pattern emerges: **stop and report**, do not proceed.

---

## Fix 6 — Bench validation (run AFTER Fixes 1-5 land cleanly)

This step replaces the originally-planned "expand to all baselines" step. The author
decided that before touching method iteration, we must validate the benchmark itself
satisfies three criteria. These three criteria together decide whether the SOTA-style
paper claim is even feasible.

### Three validation criteria

The benchmark is acceptable iff **all three** of the following hold on the dev split:

- **V1 (strong > weak)**: gpt-5.1 outperforms gpt-4o-mini on `s_eval.mean` averaged across
  all dev goals × baselines, with paired bootstrap p < 0.05. Confirms the benchmark
  measures something real.
- **V2 (headroom remains)**: gpt-5.1 + best LLM baseline (B2-R) achieves `s_eval.mean`
  ≤ 4.3 / 5.0 on dev split. If strong LLM is already saturating the rubric (mean > 4.3),
  there's no room for our method to improve and the SOTA framing is infeasible — author
  will pivot to diagnostic framing.
- **V3 (failures are systematic)**: across the 96 strong-model runs, per-dimension
  analysis of `s_eval` shows at least one dimension where ≥ 30% of runs score ≤ 3, AND
  these low scores cluster on specific slots (TRIGGER / EVIDENCE / PROCEDURE) rather than
  random across slots. Confirms our method has an attackable failure mode to target.

### Run grid

```bash
# After Fix 5 (which produced 96 runs of M/B1/B2 with gpt-4o-mini),
# add 96 more runs with gpt-5.1 on the same dev goals + B2-R baseline:

python -m paper.run_all --experiment dev \
    --methods B1,B2,B2-R \
    --seeds 17,23 \
    --model gpt-5.1
```

Total bench validation grid: 16 goals × 3 methods (B1, B2, B2-R) × 2 seeds × 2 models
(gpt-4o-mini, gpt-5.1) = **192 runs**.

Note: Fix 5's 96 M/B1/B2 runs with gpt-4o-mini already cover half. We just add the
gpt-5.1 column and the B2-R rows.

### Cost estimate

- gpt-4o-mini: ~$2 (Fix 5)
- gpt-5.1 generation: ~$8-15 (depends on actual prompt sizes; B2-R is 3-call so heavier)
- Independent rubric eval at temperature=0.0 with gpt-4o-mini for all 192: ~$1
- **Total: $11-18**, comfortably under $50 cost-cap warning.

### Output: bench validation report

Build `paper/analysis/bench_validation.py` that produces
`paper/runs/bench_validation_report.json` with this exact structure:

```json
{
  "n_runs_per_cell": int,
  "v1_strong_beats_weak": {
    "delta_s_eval_mean": float,        // gpt-5.1 mean - gpt-4o-mini mean
    "p_value_paired_bootstrap": float,
    "passes": bool                      // p < 0.05
  },
  "v2_headroom_remains": {
    "best_strong_method": "B2-R",
    "best_strong_s_eval_mean": float,
    "ceiling_threshold": 4.3,
    "passes": bool                      // mean <= 4.3
  },
  "v3_systematic_failures": {
    "low_score_dimensions": [
      {"dim": "specificity", "frac_low": 0.42},
      {"dim": "executability", "frac_low": 0.55},
      ...
    ],
    "any_dim_above_30pct_low": bool,
    "passes": bool                      // at least one dim with frac_low > 0.30
  },
  "all_three_pass": bool,
  "verdict": "go_sota" | "pivot_to_diagnostic" | "investigate_more",
  "per_method_per_model": [
    {"method": "B1", "model": "gpt-4o-mini", "s_eval_mean": float, "ci_low": float, "ci_high": float, "hard_ok_rate": float},
    ...
  ],
  "qualitative_failure_examples": [
    {"goal_id": "...", "method": "B2-R", "model": "gpt-5.1",
     "low_dim": "executability", "score": 2,
     "rationale": "..."}
  ]
}
```

The verdict logic:
- All three pass → `verdict: "go_sota"` — proceed to method iteration (D4+).
- V1 passes, V2 fails (mean > 4.3) → `verdict: "pivot_to_diagnostic"` — author switches
  framing.
- V1 fails → `verdict: "investigate_more"` — benchmark may not be measuring what we think
  it measures; author reviews qualitatively.

### Hard stop after bench validation

After running the 96-run gpt-5.1 grid and producing the report, **stop**. Do not start
method iteration, do not run more baselines, do not expand to test split. The author will
read the bench_validation_report.json and decide whether to greenlight D4 (SOTA method
iteration) or pivot.

---

## Items NOT to do (yet)

These are after-bench-validation work; do not start them:

- Reference clause drafting workflow.
- Remaining baselines runs (B2-N / B2-G / B3 / B4 / B5) — only B2-R is in bench validation.
- M method iteration (NL polish stage, rubric tuning, etc).
- Sensitivity grid expansion.
- World-perturbation experiments.
- Test-split runs of any kind.

All wait for the author's review of `bench_validation_report.json`.

---

## Open Question Codex Should Flag

If during Fix 1 you discover that the existing hard-coded user templates in Python files
contain nuances *not* captured in `BASELINES_AND_EVAL.md` (e.g., specific phrasing that
makes a test pass), **do not silently keep both versions**. Surface the divergence to the
author so we decide which version is canonical. Single source of truth lives in the prompt
files after this fixup.
