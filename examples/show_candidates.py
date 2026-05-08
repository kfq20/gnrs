from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tongworld_charter.candidate_generators import generate_candidates
from tongworld_charter.world_model import build_default_world_model, build_demo_goals


def main() -> None:
    world = build_default_world_model()
    goals = build_demo_goals()

    for goal in goals:
        print("=" * 80)
        print(f"Goal {goal.goal_id}: {goal.name}")
        print(f"Intent: {goal.intent}")
        bundle = generate_candidates(goal, world)
        for slot_type, items in sorted(bundle.candidates.items(), key=lambda item: item[0].value):
            print(f"\n[{slot_type.value}]")
            for idx, item in enumerate(items, start=1):
                print(f"  {idx}. source={item.source} hint={item.score_hint:.2f} label={item.label}")
                for payload in item.payloads:
                    print(f"     - {payload}")


if __name__ == "__main__":
    main()
