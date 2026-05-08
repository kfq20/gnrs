from __future__ import annotations

import argparse
import copy
import random
from pathlib import Path
from typing import Any

from paper.common import DATA_DIR, load_json, write_json


def perturb_projection(
    projection: dict[str, Any],
    *,
    seed: int = 17,
    room_drop_rate: float = 0.30,
    resource_family_drop_rate: float = 0.25,
    action_swap_rate: float = 0.20,
) -> dict[str, Any]:
    rng = random.Random(seed)
    perturbed = copy.deepcopy(projection)

    metadata = perturbed.setdefault("metadata", {})
    metadata["perturbation"] = {
        "seed": seed,
        "room_drop_rate": room_drop_rate,
        "resource_family_drop_rate": resource_family_drop_rate,
        "action_swap_rate": action_swap_rate,
    }

    room_families = perturbed["scene_projection"]["room_families"]
    for family in room_families.values():
        rooms = list(family.get("rooms", []))
        if len(rooms) <= 1:
            continue
        drop_count = min(len(rooms) - 1, int(round(len(rooms) * room_drop_rate)))
        drop_indices = set(rng.sample(range(len(rooms)), drop_count))
        family["rooms"] = [room for idx, room in enumerate(rooms) if idx not in drop_indices]

    families = perturbed["resource_projection"]["families"]
    family_names = sorted(families)
    drop_count = int(round(len(family_names) * resource_family_drop_rate))
    for name in rng.sample(family_names, drop_count):
        families.pop(name, None)

    support = perturbed["action_projection"]["canonical_action_support"]
    action_names = sorted(action for action, item in support.items() if item.get("direct_sources"))
    swap_count = int(round(len(action_names) * action_swap_rate))
    for action in rng.sample(action_names, swap_count):
        item = support[action]
        direct = list(item.get("direct_sources", []))
        inferred = list(item.get("inferred_sources", []))
        inferred.extend(direct)
        item["direct_sources"] = []
        item["inferred_sources"] = sorted(set(inferred))
        item["status"] = "inferred"

    return perturbed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--in", dest="in_path", default=str(DATA_DIR / "ai_town_projection_v1.json"))
    parser.add_argument("--out", default=str(DATA_DIR / "world_v1_perturbed.json"))
    args = parser.parse_args()

    projection = load_json(args.in_path)
    perturbed = perturb_projection(projection, seed=args.seed)
    write_json(Path(args.out), perturbed)
    print(f"Wrote perturbed projection to {args.out}")


if __name__ == "__main__":
    main()
