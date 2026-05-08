from __future__ import annotations

import argparse
from pathlib import Path

from paper.common import DATA_DIR, goal_from_dict, goal_full_description, load_config, load_goal_rows, split_goal_rows, write_jsonl
from paper.utils.cost_tracker import CostTracker
from paper.utils.llm_client import LLMClient


def draft_reference(goal_row: dict, client: LLMClient, *, model: str | None, seed: int | None) -> dict:
    prompt = (
        "Draft one professional grounded charter clause of 80-180 words for this management goal. "
        "It must include scope, trigger, norm body, evidence, exception, enforcement, and appeal. "
        "Return only the clause prose.\n\n"
        + goal_full_description(goal_from_dict(goal_row))
    )
    response = client.complete(
        [{"role": "system", "content": "You draft human-review reference clauses for a GNRS benchmark."}, {"role": "user", "content": prompt}],
        model=model,
        seed=seed,
        role="reference_draft",
        experiment="references",
        method="reference",
        goal_id=str(goal_row["goal_id"]),
        prompt_version="references_v1",
    )
    return {
        "goal_id": goal_row["goal_id"],
        "scene_family": goal_row.get("scene_family"),
        "category": goal_row.get("category"),
        "reference_clause": response.content.strip(),
        "author_status": "draft",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=50)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--model")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--out", default=str(DATA_DIR / "references_v1.jsonl"))
    args = parser.parse_args()

    cfg = load_config()
    rows = split_goal_rows(load_goal_rows(cfg))["test"][: args.n]
    tracker = CostTracker()
    client = LLMClient.from_config(tracker=tracker, dry_run=args.dry_run)
    model = args.model or cfg.get("llm", {}).get("strong_model") or cfg.get("llm", {}).get("cheap_model")
    refs = [draft_reference(row, client, model=model, seed=args.seed + idx) for idx, row in enumerate(rows)]
    write_jsonl(Path(args.out), refs)
    print(f"Wrote {len(refs)} reference drafts to {args.out}")


if __name__ == "__main__":
    main()
