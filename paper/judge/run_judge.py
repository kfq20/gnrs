from __future__ import annotations

import argparse
import random
from pathlib import Path
from typing import Any

from paper.baselines.prompting import load_prompt
from paper.common import RUNS_DIR, goal_from_dict, goal_full_description, load_config, load_json, write_json
from paper.eval.independent_scorer import _clean_score
from paper.utils.cost_tracker import CostTracker
from paper.utils.llm_client import LLMClient


def collect(root: Path) -> list[dict[str, Any]]:
    rows = []
    for path in root.glob("**/*.json"):
        try:
            item = load_json(path)
        except Exception:
            continue
        if "goal" in item and "nl_clause" in item:
            rows.append({**item, "_path": str(path)})
    return rows


def score_one(goal, clause: str, client: LLMClient, *, model: str, role: str, seed: int | None) -> dict[str, Any]:
    data, _ = client.complete_json(
        [
            {"role": "system", "content": load_prompt("judge.v1.txt")},
            {"role": "user", "content": "Management goal:\n" + goal_full_description(goal) + "\n\nClause:\n" + clause},
        ],
        model=model,
        seed=seed,
        temperature=0.0,
        role=role,
        experiment="judge",
        method="judge",
        goal_id=goal.goal_id,
        prompt_version="judge.v1",
    )
    return _clean_score(dict(data))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", default=str(RUNS_DIR / "main"))
    parser.add_argument("--n", type=int, default=300)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--out", default=str(RUNS_DIR / "judge_results.json"))
    args = parser.parse_args()

    cfg = load_config()
    rng = random.Random(args.seed)
    rows = collect(Path(args.runs))
    rng.shuffle(rows)
    rows = rows[: args.n]
    tracker = CostTracker()
    client = LLMClient.from_config(tracker=tracker, dry_run=args.dry_run)
    model_a = cfg.get("llm", {}).get("judge_model_a", "gpt-4o-mini")
    model_b = cfg.get("llm", {}).get("judge_model_b", "gpt-4o-mini")

    out = []
    for idx, row in enumerate(rows):
        goal = goal_from_dict(row["goal"])
        score_a = score_one(goal, row["nl_clause"], client, model=model_a, role="judge_opus", seed=args.seed + idx)
        score_b = score_one(goal, row["nl_clause"], client, model=model_b, role="judge_gpt4o", seed=args.seed + 10_000 + idx)
        out.append(
            {
                "goal_id": goal.goal_id,
                "method": row.get("method"),
                "seed": row.get("seed"),
                "judge_a": score_a,
                "judge_b": score_b,
                "consensus_mean": (score_a["mean"] + score_b["mean"]) / 2.0,
            }
        )
    write_json(args.out, {"items": out, "model_a": model_a, "model_b": model_b})
    print(f"Wrote {len(out)} judge results to {args.out}")


if __name__ == "__main__":
    main()

