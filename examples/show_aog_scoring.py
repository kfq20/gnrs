from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tongworld_charter.aog_scoring import assemble_and_score, format_aog_breakdown
from tongworld_charter.world_model import build_default_world_model, build_demo_goals


def main() -> None:
    world = build_default_world_model()
    for goal in build_demo_goals():
        result, breakdown = assemble_and_score(goal, world)
        print("=" * 80)
        print(f"Goal {goal.goal_id}: {goal.name}")
        print(f"Title: {result.graph.title}")
        print(format_aog_breakdown(breakdown))
        print("Top decisions:")
        for slot_type, decision in sorted(result.decisions.items(), key=lambda item: item[0].value):
            labels = ", ".join(candidate.label for candidate in decision.chosen)
            print(f"- {slot_type.value}: {labels}")


if __name__ == "__main__":
    main()
