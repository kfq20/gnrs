from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from paper.baselines import b1_vanilla, b2_grounding, b2_n, b2_refine, b2_schema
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
from paper.run_search import SearchOptions, run_method
from paper.utils.cost_tracker import CostTracker
from paper.utils.llm_client import LLMClient
from tongworld_charter.aog_scoring import score_aog_with_ai_town


def _methods(config: dict[str, Any], experiment: str, override: str | None) -> list[str]:
    if override:
        return [item.strip() for item in override.split(",") if item.strip()]
    if experiment == "dev":
        return list(config.get("dev", {}).get("methods", ["M", "B1", "B2"]))
    return list(config.get("main", {}).get("methods", []))


def _goal_rows(config: dict[str, Any], experiment: str, limit: int | None) -> list[dict[str, Any]]:
    splits = split_goal_rows(load_goal_rows(config))
    if experiment == "dev":
        rows = splits["dev"]
    elif experiment == "ood":
        rows = splits["ood"]
    else:
        rows = splits["test"]
    if limit is not None:
        rows = rows[:limit]
    return rows


def _dispatch(
    method: str,
    goal,
    world,
    projection,
    client: LLMClient,
    *,
    config: dict[str, Any],
    seed: int,
    model: str | None,
    dry_steps: int | None,
) -> dict[str, Any]:
    if method == "B1":
        return b1_vanilla.run(goal, client, model=model, seed=seed)
    if method == "B2":
        return b2_schema.run(goal, client, model=model, seed=seed, world=world, projection=projection, method="B2")
    if method == "B2-G":
        return b2_grounding.run(goal, client, world=world, projection=projection, model=model, seed=seed)
    if method == "B2-N":
        return b2_n.run(
            goal,
            client,
            world=world,
            projection=projection,
            n=int(config.get("main", {}).get("b2_n", 8)),
            model=model,
            seed=seed,
        )
    if method == "B2-R":
        return b2_refine.run(goal, client, world=world, projection=projection, model=model, seed=seed)
    if method in {"M", "B3", "B4", "B5"}:
        options = SearchOptions(
            steps=dry_steps or int(config.get("main", {}).get("search_steps", 200)),
            temperature=float(config.get("main", {}).get("search_temperature", 0.08)),
        )
        return run_method(method, goal, world, projection, seed=seed, client=client, model=model, options=options)
    raise ValueError(f"Unknown method: {method}")


def _serialize(product: dict[str, Any], method: str, goal, seed: int, world_seed: str, world, projection) -> dict[str, Any]:
    assembly = product.get("assembly")
    s_search = product.get("s_search")
    if s_search is None and assembly is not None:
        s_search = score_aog_with_ai_town(goal, assembly.graph, world, projection)
    return {
        "experiment": "",
        "method": method,
        "goal_id": goal.goal_id,
        "seed": seed,
        "world_seed": world_seed,
        "goal": goal_to_dict(goal),
        "schema": product.get("schema"),
        "nl_clause": product.get("nl_clause"),
        "aog": aog_to_dict(assembly.graph) if assembly is not None else None,
        "s_search": to_plain_data(s_search) if s_search is not None else None,
        "search_trace": to_plain_data(product.get("search_trace")),
        "filter_stats": product.get("filter_stats"),
        "reverse_parse_error": product.get("reverse_parse_error"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment", choices=["dev", "main", "ood"], default="dev")
    parser.add_argument("--methods")
    parser.add_argument("--limit-goals", type=int)
    parser.add_argument("--seeds")
    parser.add_argument("--model")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--dry-steps", type=int, default=5)
    parser.add_argument("--skip-eval", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    config = load_config()
    world, projection = load_world_and_projection(config, include_ai_town=True)
    tracker = CostTracker()
    client = LLMClient.from_config(tracker=tracker, dry_run=args.dry_run)
    methods = _methods(config, args.experiment, args.methods)
    seeds = [int(item) for item in args.seeds.split(",")] if args.seeds else list(config.get("seeds", [17, 23, 42]))
    rows = _goal_rows(config, args.experiment, args.limit_goals)
    out_dir = RUNS_DIR / args.experiment
    out_dir.mkdir(parents=True, exist_ok=True)

    completed = 0
    for row in rows:
        goal = goal_from_dict(row)
        for method in methods:
            for seed in seeds:
                out_path = out_dir / f"{method}_{goal.goal_id}_{seed}.json"
                if out_path.exists() and not args.force:
                    continue
                try:
                    product = _dispatch(
                        method,
                        goal,
                        world,
                        projection,
                        client,
                        config=config,
                        seed=seed,
                        model=args.model,
                        dry_steps=args.dry_steps if args.dry_run else None,
                    )
                    run = _serialize(product, method, goal, seed, "world_v1", world, projection)
                    run["status"] = "ok"
                    if not args.skip_eval:
                        run["s_eval"] = score_clause(
                            goal,
                            run["nl_clause"] or "",
                            client,
                            model=args.model,
                            seed=seed,
                            method=method,
                            experiment=args.experiment,
                        )
                except Exception as exc:
                    run = {
                        "experiment": args.experiment,
                        "method": method,
                        "goal_id": goal.goal_id,
                        "seed": seed,
                        "world_seed": "world_v1",
                        "goal": goal_to_dict(goal),
                        "dry_run": bool(args.dry_run),
                        "status": "error",
                        "error": str(exc),
                    }
                run["experiment"] = args.experiment
                run["dry_run"] = bool(args.dry_run)
                write_json(out_path, run)
                completed += 1
                print(f"Wrote {out_path}", flush=True)
    print(f"Completed {completed} run(s). Cost so far: ${tracker.total_cost():.4f}", flush=True)


if __name__ == "__main__":
    main()
