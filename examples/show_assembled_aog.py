from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tongworld_charter.aog_assembly import assemble_initial_aog
from tongworld_charter.world_model import build_default_world_model, build_demo_goals


def main() -> None:
    world = build_default_world_model()
    goal = build_demo_goals()[0]
    result = assemble_initial_aog(goal, world)

    print(f"Goal {goal.goal_id}: {goal.name}")
    print(f"Clause title: {result.graph.title}")
    print("\n[Assembly decisions]")
    for slot_type, decision in sorted(result.decisions.items(), key=lambda item: item[0].value):
        print(f"- {slot_type.value}")
        for candidate in decision.chosen:
            print(f"  source={candidate.source} hint={candidate.score_hint:.2f} label={candidate.label}")
            for payload in candidate.payloads:
                print(f"    * {payload}")

    print("\n[Mermaid]")
    print("\n".join(result.graph.to_mermaid_lines()))


if __name__ == "__main__":
    main()
