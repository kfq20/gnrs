from __future__ import annotations

import argparse
from typing import Any

from paper.baselines.prompting import load_prompt
from paper.common import goal_from_dict, goal_full_description, load_json, write_json
from paper.utils.cost_tracker import CostTracker
from paper.utils.llm_client import LLMClient
from tongworld_charter.representations import AtomicGoal


DIMENSIONS = ("specificity", "executability", "fluency", "professional_readability", "faithfulness")


def _clean_score(data: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    values = []
    for dim in DIMENSIONS:
        try:
            value = int(data.get(dim, 3))
        except (TypeError, ValueError):
            value = 3
        value = max(1, min(5, value))
        cleaned[dim] = value
        values.append(value)
    cleaned["mean"] = sum(values) / len(values)
    cleaned["rationale"] = str(data.get("rationale", ""))[:500]
    return cleaned


def score_clause(
    goal: AtomicGoal,
    clause: str,
    client: LLMClient,
    *,
    model: str | None = None,
    seed: int | None = None,
    method: str = "",
    experiment: str = "eval",
    role: str = "rubric_eval",
) -> dict[str, Any]:
    data, _ = client.complete_json(
        [
            {"role": "system", "content": load_prompt("independent_rubric.v1.txt")},
            {
                "role": "user",
                "content": (
                    "Management goal:\n"
                    + goal_full_description(goal)
                    + "\n\nCharter clause:\n"
                    + clause
                    + "\n\nReturn strict JSON with specificity, executability, fluency, professional_readability, faithfulness, rationale."
                ),
            },
        ],
        model=model,
        seed=seed,
        temperature=0.0,
        role=role,
        experiment=experiment,
        method=method,
        goal_id=goal.goal_id,
        prompt_version="independent_rubric.v1",
    )
    return _clean_score(dict(data))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_json")
    parser.add_argument("--out")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    run = load_json(args.run_json)
    goal = goal_from_dict(run["goal"])
    tracker = CostTracker()
    client = LLMClient.from_config(tracker=tracker, dry_run=args.dry_run)
    score = score_clause(goal, run["nl_clause"], client, method=run.get("method", ""), seed=run.get("seed"))
    run["s_eval"] = score
    if args.out:
        write_json(args.out, run)
    else:
        print(score)


if __name__ == "__main__":
    main()

