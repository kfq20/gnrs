"""Show the AI-town data projection used by later charter-pipeline stages.

Run:
    PYTHONPATH=src python3 examples/show_ai_town_projection.py
    PYTHONPATH=src python3 examples/show_ai_town_projection.py --write
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tongworld_charter.ai_town_adapter import build_ai_town_projection, write_ai_town_projection


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data" / "ai_town_projection_v1.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="write data/ai_town_projection_v1.json")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    projection = build_ai_town_projection()
    counts = projection["metadata"]["counts"]
    support = projection["action_projection"]["canonical_action_support"]
    scene_support = projection["scene_projection"]["current_scene_support"]

    print("AI-town projection")
    print(f"- child action defs: {counts['child_action_defs']}")
    print(f"- npc action names: {counts['npc_action_names']}")
    print(f"- composite actions: {counts['composite_actions']}")
    print(f"- resources: {counts['resources']}")
    print(f"- rooms: {counts['rooms']}")
    print()
    print("Canonical action support:")
    for name, item in support.items():
        print(f"- {name}: {item['status']} | direct={item['direct_sources']} | inferred={item['inferred_sources']}")
    print()
    print("Current scene support:")
    for name, item in scene_support.items():
        rooms = ", ".join(item["rooms"][:4])
        suffix = "..." if len(item["rooms"]) > 4 else ""
        print(f"- {name}: {item['status']} | rooms={rooms}{suffix}")

    if args.write:
        write_ai_town_projection(args.output)
        print()
        print(f"Wrote {args.output}")
    else:
        print()
        print("Use --write to persist the full projection JSON.")

    if not args.write:
        return

    # Validate that the just-written file remains JSON-readable.
    json.loads(args.output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
