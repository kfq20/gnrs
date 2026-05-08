from __future__ import annotations

import argparse
import random
from pathlib import Path
from typing import Any, Mapping

from paper.common import (
    RUNS_DIR,
    aog_to_dict,
    goal_from_dict,
    goal_to_dict,
    load_config,
    load_goal_rows,
    load_world_and_projection,
    split_goal_rows,
    to_plain_data,
    write_json,
)
from paper.eval.independent_scorer import score_clause
from paper.nl_renderer import render_aog
from paper.run_search import PaperAOGSearch, SearchOptions, build_bundle
from paper.utils.cost_tracker import CostTracker
from paper.utils.llm_client import LLMClient
from tongworld_charter.candidate_generators import CandidateBundle, SlotCandidate
from tongworld_charter.charter_aog import SlotType


SLOT_GROUPS = {
    "SCOPE": (SlotType.ROLE_SET, SlotType.SCENE_SET, SlotType.OBJECT_SET),
    "TRIGGER": (SlotType.EVENT_TRIGGER, SlotType.TIME_TRIGGER, SlotType.STATE_TRIGGER, SlotType.TRIGGER_PARAMETER),
    "NORM_BODY": (SlotType.OBLIGATION, SlotType.PROHIBITION, SlotType.MIXED_NORM, SlotType.REQUIRED_ACTION, SlotType.FORBIDDEN_ACTION),
    "EVIDENCE_POLICY": (SlotType.EVIDENCE_ATOM, SlotType.MULTI_EVIDENCE_AND, SlotType.MULTI_EVIDENCE_OR),
    "PROCEDURE": (SlotType.EXCEPTION, SlotType.ENFORCEMENT, SlotType.APPEAL, SlotType.ENFORCEMENT_PARAMETER, SlotType.APPEAL_PARAMETER),
}


def build_distractor_pool(
    rows: list[Mapping[str, Any]],
    world,
    projection,
    client: LLMClient,
    *,
    model: str | None,
    seed: int,
    limit: int,
) -> dict[SlotType, list[SlotCandidate]]:
    pool: dict[SlotType, list[SlotCandidate]] = {}
    for idx, row in enumerate(rows[:limit]):
        goal = goal_from_dict(row)
        bundle, _ = build_bundle(goal, world, projection, client, include_ai_town=True, with_llm=True, model=model, seed=seed + idx)
        for slot, items in bundle.candidates.items():
            pool.setdefault(slot, []).extend(items)
    return pool


def degrade_bundle(bundle: CandidateBundle, slot_group: str, pool: dict[SlotType, list[SlotCandidate]], *, seed: int) -> CandidateBundle:
    rng = random.Random(seed)
    degraded = CandidateBundle(goal_id=bundle.goal_id, title=bundle.title)
    target_slots = SLOT_GROUPS[slot_group]
    for slot, items in bundle.candidates.items():
        if slot not in target_slots:
            degraded.candidates[slot] = list(items)
            continue
        distractors = list(pool.get(slot, ()))
        if not distractors:
            degraded.candidates[slot] = list(items)
            continue
        count = max(1, len(items))
        degraded.candidates[slot] = [rng.choice(distractors) for _ in range(count)]
    return degraded


def run_one(goal, world, projection, client, *, slot_group: str, seed: int, model: str | None, options: SearchOptions, pool):
    bundle, filter_stats = build_bundle(goal, world, projection, client, include_ai_town=True, with_llm=True, model=model, seed=seed)
    degraded = degrade_bundle(bundle, slot_group, pool, seed=seed)
    search = PaperAOGSearch(world, seed=seed, include_ai_town=True, ai_town_projection=projection, use_ai_town_score=True)
    result = search.run_with_bundle(goal, degraded, steps=options.steps, temperature=options.temperature)
    clause = render_aog(goal, result.best_assembly.graph)
    s_eval = score_clause(goal, clause, client, model=model, seed=seed, method=f"sensitivity_{slot_group}", experiment="sensitivity")
    return {
        "experiment": "sensitivity",
        "slot_group": slot_group,
        "goal_id": goal.goal_id,
        "seed": seed,
        "goal": goal_to_dict(goal),
        "nl_clause": clause,
        "aog": aog_to_dict(result.best_assembly.graph),
        "s_search": to_plain_data(result.best_breakdown),
        "s_eval": s_eval,
        "search_trace": to_plain_data(result.trace),
        "filter_stats": filter_stats,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--slot", choices=sorted(SLOT_GROUPS), required=True)
    parser.add_argument("--limit-goals", type=int, default=3)
    parser.add_argument("--pool-limit", type=int, default=20)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--steps", type=int, default=20)
    parser.add_argument("--model")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    cfg = load_config()
    world, projection = load_world_and_projection(cfg, include_ai_town=True)
    rows = split_goal_rows(load_goal_rows(cfg))["test"]
    tracker = CostTracker()
    client = LLMClient.from_config(tracker=tracker, dry_run=args.dry_run)
    pool = build_distractor_pool(rows, world, projection, client, model=args.model, seed=args.seed, limit=args.pool_limit)
    out_dir = RUNS_DIR / "sensitivity" / args.slot
    out_dir.mkdir(parents=True, exist_ok=True)
    options = SearchOptions(steps=args.steps)

    for idx, row in enumerate(rows[: args.limit_goals]):
        goal = goal_from_dict(row)
        out = out_dir / f"{args.slot}_{goal.goal_id}_{args.seed}.json"
        if out.exists() and not args.force:
            continue
        write_json(out, run_one(goal, world, projection, client, slot_group=args.slot, seed=args.seed + idx, model=args.model, options=options, pool=pool))
        print(f"Wrote {out}")
    print(f"Cost so far: ${tracker.total_cost():.4f}")


if __name__ == "__main__":
    main()
