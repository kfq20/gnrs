from __future__ import annotations

import json
import re
import sys
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


PAPER_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PAPER_DIR.parent
SRC_DIR = PROJECT_ROOT / "src"
DATA_DIR = PROJECT_ROOT / "data"
RUNS_DIR = PAPER_DIR / "runs"
DEFAULT_CONFIG_PATH = PAPER_DIR / "configs" / "main.yaml"


def ensure_src_path() -> None:
    for path in (str(SRC_DIR), str(PROJECT_ROOT)):
        if path not in sys.path:
            sys.path.insert(0, path)


ensure_src_path()

from tongworld_charter.ai_town_adapter import build_ai_town_world_model, load_ai_town_projection
from tongworld_charter.charter_aog import CharterAOG, NodeKind, SlotType
from tongworld_charter.representations import AtomicGoal
from tongworld_charter.world_model import TongWorldModel, build_default_world_model


def load_json(path: str | Path) -> Any:
    path = Path(path)
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: str | Path, data: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_config(path: str | Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    # The file is JSON-in-YAML for zero-dependency parsing.
    return dict(load_json(path))


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: str | Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(dict(row), ensure_ascii=False) + "\n")


def data_path(name: str) -> Path:
    return DATA_DIR / name


def resolve_goal_library(config: Mapping[str, Any] | None = None) -> Path:
    cfg = config or load_config()
    data_cfg = cfg.get("data", {})
    preferred = DATA_DIR / str(data_cfg.get("goal_library", "atomic_goal_library_v2.json"))
    if preferred.exists():
        return preferred
    fallback = DATA_DIR / str(data_cfg.get("fallback_goal_library", "atomic_goal_library_v1.json"))
    return fallback


def goal_from_dict(item: Mapping[str, Any]) -> AtomicGoal:
    return AtomicGoal(
        goal_id=str(item["goal_id"]),
        name=str(item["name"]),
        category=str(item["category"]),
        intent=str(item.get("intent", item.get("description", ""))),
        organization_type=str(item.get("organization_type", "tongworld_org")),
        scene_tags=tuple(str(x) for x in item.get("scene_tags", ())),
        roles=tuple(str(x) for x in item.get("roles", ())),
        objects=tuple(str(x) for x in item.get("objects", ())),
        preferred_values={str(k): float(v) for k, v in dict(item.get("preferred_values", {})).items()},
        required_actions=tuple(str(x) for x in item.get("required_actions", ())),
        forbidden_actions=tuple(str(x) for x in item.get("forbidden_actions", ())),
        required_observables=tuple(str(x) for x in item.get("required_observables", ())),
        required_evidence=tuple(str(x) for x in item.get("required_evidence", ())),
    )


def goal_to_dict(goal: AtomicGoal, extras: Mapping[str, Any] | None = None) -> dict[str, Any]:
    data = asdict(goal)
    for key in (
        "scene_tags",
        "roles",
        "objects",
        "required_actions",
        "forbidden_actions",
        "required_observables",
        "required_evidence",
    ):
        data[key] = list(data[key])
    if extras:
        data.update(dict(extras))
    return data


def load_goals(config: Mapping[str, Any] | None = None, path: str | Path | None = None) -> list[AtomicGoal]:
    goal_path = Path(path) if path else resolve_goal_library(config)
    raw = load_json(goal_path)
    return [goal_from_dict(item) for item in raw]


def load_goal_rows(config: Mapping[str, Any] | None = None, path: str | Path | None = None) -> list[dict[str, Any]]:
    goal_path = Path(path) if path else resolve_goal_library(config)
    return [dict(item) for item in load_json(goal_path)]


def split_goal_rows(rows: Sequence[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    by_family = group_by(rows, "scene_family")
    ood = list(by_family.pop("open_space_navigation", []))
    dev: list[dict[str, Any]] = []
    test: list[dict[str, Any]] = []
    family_remainders: list[list[dict[str, Any]]] = []
    for _, family_goals in sorted(by_family.items()):
        ordered = sorted((dict(row) for row in family_goals), key=lambda item: str(item["goal_id"]))
        dev.extend(ordered[:2])
        family_remainders.append(ordered[2:])
    while len(dev) < 16 and any(family_remainders):
        family_remainders.sort(key=lambda items: (-len(items), str(items[0]["goal_id"]) if items else ""))
        chosen_group = family_remainders[0]
        if not chosen_group:
            break
        dev.append(chosen_group.pop(0))
    for remainder in family_remainders:
        test.extend(remainder)
    return {"dev": dev, "test": test, "ood": [dict(row) for row in ood]}


def load_world_and_projection(
    config: Mapping[str, Any] | None = None,
    *,
    include_ai_town: bool = True,
    projection_path: str | Path | None = None,
) -> tuple[TongWorldModel, dict[str, Any]]:
    cfg = config or load_config()
    if projection_path is None:
        projection_name = str(cfg.get("data", {}).get("world_projection", "ai_town_projection_v1.json"))
        projection_path = DATA_DIR / projection_name
    projection = load_ai_town_projection(Path(projection_path))
    world = build_ai_town_world_model(projection) if include_ai_town else build_default_world_model()
    return world, projection


def group_by(items: Iterable[Any], key: str) -> dict[str, list[Any]]:
    groups: dict[str, list[Any]] = {}
    for item in items:
        value = getattr(item, key, None)
        if value is None and isinstance(item, Mapping):
            value = item.get(key)
        groups.setdefault(str(value), []).append(item)
    return groups


def split_goals(goals: Sequence[AtomicGoal]) -> dict[str, list[AtomicGoal]]:
    by_family = group_by(goals, "scene_family")
    if "None" in by_family:
        # AtomicGoal does not carry scene_family. Fall back to metadata-less grouping by category.
        by_family = group_by(goals, "category")
    ood = list(by_family.pop("open_space_navigation", []))
    dev: list[AtomicGoal] = []
    test: list[AtomicGoal] = []
    for _, family_goals in sorted(by_family.items()):
        ordered = sorted(family_goals, key=lambda goal: goal.goal_id)
        dev.extend(ordered[:2])
        test.extend(ordered[2:])
    return {"dev": dev, "test": test, "ood": ood}


def goal_full_description(goal: AtomicGoal) -> str:
    values = ", ".join(f"{key}={value:.2f}" for key, value in sorted(goal.preferred_values.items()))
    return (
        f"{goal.goal_id} / {goal.name}\n"
        f"Intent: {goal.intent}\n"
        f"Category: {goal.category}\n"
        f"Organization: {goal.organization_type}\n"
        f"Roles: {', '.join(goal.roles) or 'none'}\n"
        f"Scenes: {', '.join(goal.scene_tags) or 'none'}\n"
        f"Objects: {', '.join(goal.objects) or 'none'}\n"
        f"Required actions: {', '.join(goal.required_actions) or 'none'}\n"
        f"Forbidden actions: {', '.join(goal.forbidden_actions) or 'none'}\n"
        f"Required observables: {', '.join(goal.required_observables) or 'none'}\n"
        f"Required evidence: {', '.join(goal.required_evidence) or 'none'}\n"
        f"Preferred values: {values}"
    )


def compact_world_summary(world: TongWorldModel, projection: Mapping[str, Any], limit: int = 40) -> dict[str, Any]:
    raw_actions = projection["action_projection"]["raw_action_sources"]
    room_families = projection["scene_projection"]["room_families"]
    direct_actions = [
        action
        for action, item in projection["action_projection"]["canonical_action_support"].items()
        if item.get("direct_sources")
    ]
    return {
        "roles": list(world.roles[:limit]),
        "canonical_actions": list(world.actions[:limit]),
        "observables": list(world.observables[:limit]),
        "evidence_channels": list(world.evidence_channels[:limit]),
        "scenes": list(world.scenes[:limit]),
        "ai_town_direct_actions": direct_actions[:limit],
        "ai_town_raw_actions": list(raw_actions.get("child_actions", [])[:limit]),
        "ai_town_room_families": list(room_families.keys())[:limit],
        "ai_town_evidence_channels": list(projection["evidence_projection"].keys())[:limit],
    }


def payloads_by_slot(graph: CharterAOG) -> dict[str, list[str]]:
    slots: dict[str, list[str]] = {}
    for node in graph.nodes.values():
        if node.kind == NodeKind.TERMINAL:
            slots.setdefault(node.slot_type.value, []).append(str(node.label))
    return slots


def aog_to_dict(graph: CharterAOG) -> dict[str, Any]:
    return {
        "clause_id": graph.clause_id,
        "title": graph.title,
        "root_id": graph.root_id,
        "parameters": dict(graph.parameters),
        "value_vector": dict(graph.value_vector),
        "metadata": dict(graph.metadata),
        "nodes": {
            node_id: {
                "node_id": node.node_id,
                "kind": node.kind.value,
                "slot_type": node.slot_type.value,
                "label": node.label,
                "children": list(node.children),
                "selection_mode": node.selection_mode.value if node.selection_mode else None,
                "payload": dict(node.payload or {}),
            }
            for node_id, node in graph.nodes.items()
        },
        "edges": [asdict(edge) for edge in graph.edges],
    }


def to_plain_data(value: Any) -> Any:
    if is_dataclass(value):
        return {k: to_plain_data(v) for k, v in asdict(value).items()}
    if isinstance(value, Mapping):
        return {str(k): to_plain_data(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_plain_data(v) for v in value]
    if hasattr(value, "value"):
        return value.value
    return value


def extract_json(text: str) -> Any:
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        text = fenced.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start_candidates = [idx for idx in (text.find("{"), text.find("[")) if idx >= 0]
        if not start_candidates:
            raise
        start = min(start_candidates)
        end = max(text.rfind("}"), text.rfind("]"))
        if end <= start:
            raise
        return json.loads(text[start : end + 1])


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0
