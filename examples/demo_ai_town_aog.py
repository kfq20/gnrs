"""AI-town grounded AOG demo.

This demo uses real AI-town fields (rooms, actions, resources, evidence logs)
to generate and score AOG candidates. It is separate from the old MVP demo so
the original abstract pipeline remains stable.

Run:
    PYTHONPATH=src python3 examples/demo_ai_town_aog.py
    PYTHONPATH=src python3 examples/demo_ai_town_aog.py --goal AITOWN-G002
"""

from __future__ import annotations

import argparse
from collections import Counter

from tongworld_charter.ai_town_adapter import (
    build_ai_town_native_goals,
    build_ai_town_world_model,
    load_ai_town_projection,
)
from tongworld_charter.aog_assembly import AOGAssembler
from tongworld_charter.aog_scoring import format_ai_town_breakdown, score_aog_with_ai_town
from tongworld_charter.aog_search import AOGSearch
from tongworld_charter.candidate_generators import generate_candidates
from tongworld_charter.charter_aog import NodeKind


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--goal", default="AITOWN-G001")
    parser.add_argument("--steps", type=int, default=8)
    parser.add_argument("--list-goals", action="store_true", help="List AI-town-native atomic goals and exit.")
    parser.add_argument("--all", action="store_true", help="Run a compact AOG grounding score table for all AI-town goals.")
    args = parser.parse_args()

    projection = load_ai_town_projection()
    world = build_ai_town_world_model(projection)
    goals = build_ai_town_native_goals()

    if args.list_goals:
        print("Available AI-town-native atomic goals")
        print("=" * 72)
        for item in goals:
            print(f"{item.goal_id}  {item.name}  scenes={','.join(item.scene_tags)}")
        return

    if args.all:
        print("AI-town grounded AOG batch demo")
        print("=" * 96)
        print("goal_id      real   total  direct inferred missing  name")
        for item in goals:
            bundle = generate_candidates(item, world, include_ai_town=True, ai_town_projection=projection)
            preferred = {
                slot: max(candidates, key=lambda candidate: candidate.score_hint)
                for slot, candidates in bundle.candidates.items()
                if candidates
            }
            assembly = AOGAssembler().assemble(item, bundle, preferred=preferred)
            breakdown = score_aog_with_ai_town(item, assembly.graph, world, projection)
            print(
                f"{item.goal_id:<11} {breakdown.real_data_grounding:.3f}  {breakdown.total:.3f}  "
                f"{breakdown.direct_support:<6} {breakdown.inferred_support:<8} {breakdown.missing_support:<7}  {item.name}"
            )
        return

    goal = next((item for item in goals if item.goal_id == args.goal), None)
    if goal is None:
        raise SystemExit(f"Unknown goal {args.goal}. Available: {', '.join(g.goal_id for g in goals)}")

    print("AI-town grounded AOG demo")
    print("=" * 72)
    print(f"goal_id      : {goal.goal_id}")
    print(f"name         : {goal.name}")
    print(f"scene_tags   : {', '.join(goal.scene_tags)}")
    print(f"objects      : {', '.join(goal.objects)}")
    print(f"required_act : {', '.join(goal.required_actions) or '-'}")
    print(f"forbidden_act: {', '.join(goal.forbidden_actions) or '-'}")
    print(f"observables  : {', '.join(goal.required_observables)}")
    print(f"evidence     : {', '.join(goal.required_evidence)}")
    print()

    bundle = generate_candidates(goal, world, include_ai_town=True, ai_town_projection=projection)
    source_counts = Counter(candidate.source for items in bundle.candidates.values() for candidate in items)
    slot_counts = {slot.value: len(items) for slot, items in bundle.candidates.items()}
    print("Candidate bundle")
    print("- by source:", dict(source_counts))
    print("- by slot  :", slot_counts)
    print()

    preferred = {
        slot: max(items, key=lambda candidate: candidate.score_hint)
        for slot, items in bundle.candidates.items()
        if items
    }
    assembly = AOGAssembler().assemble(goal, bundle, preferred=preferred)
    breakdown = score_aog_with_ai_town(goal, assembly.graph, world, projection)

    print("Selected AOG terminals")
    for node in assembly.graph.nodes.values():
        if node.kind == NodeKind.TERMINAL:
            print(f"- {node.slot_type.value}: {node.label}")
    print()

    print("AI-town grounding score")
    print(format_ai_town_breakdown(breakdown))
    print()

    search = AOGSearch(world, include_ai_town=True, ai_town_projection=projection, use_ai_town_score=True, seed=41)
    result = search.run(goal, steps=args.steps)
    searched_breakdown = score_aog_with_ai_town(goal, result.best_assembly.graph, world, projection)

    print(f"AOG search ({args.steps} steps, acceptance uses AI-town grounding score)")
    print(format_ai_town_breakdown(searched_breakdown))
    print("recent moves:")
    for item in result.trace[-min(6, len(result.trace)):]:
        flag = "accepted" if item.accepted else "rejected"
        print(f"- step={item.step} family={item.move_family} op={item.operator_type} slot={item.slot_type} score={item.score:.3f} {flag}")


if __name__ == "__main__":
    main()
