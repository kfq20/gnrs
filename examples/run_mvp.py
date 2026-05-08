from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tongworld_charter.scoring import format_breakdown, score_clause
from tongworld_charter.search import ClauseSearch
from tongworld_charter.world_model import build_default_world_model, build_demo_goals, build_seed_clause


def main() -> None:
    world = build_default_world_model()
    goals = build_demo_goals()
    search = ClauseSearch(world=world, seed=17)

    print("TongWorld structured charter MVP")
    print("=" * 72)
    print("This demo shows: atomic goal -> AOG-style clause graph -> scored search")

    for goal in goals:
        print("\n" + "-" * 72)
        print(f"Goal {goal.goal_id}: {goal.name}")
        print(f"Intent: {goal.intent}")
        print(f"Preferred values: {goal.preferred_values}")

        seed_clause = build_seed_clause(goal)
        seed_score = score_clause(goal, seed_clause, world)
        print("\n[Seed clause]")
        print(seed_clause.render_structured_text())
        print(format_breakdown(seed_score))

        result = search.run(goal, steps=60)
        print("\n[Best clause after MCMC-style search]")
        print(result.best_clause.render_structured_text())
        print(format_breakdown(result.best_breakdown))

        print("\n[Recent accepted search steps]")
        accepted = [step for step in result.trace if step.accepted][-6:]
        for step in accepted:
            print(f"step={step.step:02d} op={step.operation} score={step.score:.3f} title={step.title}")


if __name__ == "__main__":
    main()
