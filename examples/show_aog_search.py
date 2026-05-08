from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tongworld_charter.aog_scoring import assemble_and_score, format_aog_breakdown
from tongworld_charter.aog_search import AOGSearch
from tongworld_charter.world_model import build_default_world_model, build_demo_goals


def main() -> None:
    world = build_default_world_model()
    search = AOGSearch(world=world, seed=31)

    for goal in build_demo_goals():
        print("=" * 80)
        print(f"Goal {goal.goal_id}: {goal.name}")
        initial_result, initial_score = assemble_and_score(goal, world)
        print("[Initial assembled AOG]")
        print(format_aog_breakdown(initial_score))

        search_result = search.run(goal, steps=40)
        print("\n[Best searched AOG]")
        print(format_aog_breakdown(search_result.best_breakdown))

        print("\n[Recent accepted edits]")
        accepted = [step for step in search_result.trace if step.accepted][-8:]
        for step in accepted:
            print(
                f"step={step.step:02d} family={step.move_family} op={step.operator_type} slot={step.slot_type} "
                f"candidate={step.candidate_label} score={step.score:.3f}"
            )


if __name__ == "__main__":
    main()
