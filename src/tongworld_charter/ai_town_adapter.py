from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping, Sequence

from .data_loader import DATA_DIR
from .representations import AtomicGoal
from .world_model import TongWorldModel, build_default_world_model


AI_TOWN_DIR = DATA_DIR / "ai_town"
AI_TOWN_PROJECTION_PATH = DATA_DIR / "ai_town_projection_v1.json"


@dataclass(frozen=True)
class ChildActionDef:
    name: str
    description: str
    usage: str
    video: str


@dataclass(frozen=True)
class CompositeActionDef:
    name: str
    description: str
    params: tuple[Mapping[str, Any], ...]
    animations: tuple[str, ...]


@dataclass(frozen=True)
class AiTownResource:
    resource_id: str
    path: str
    type: str
    owl: str
    food_category: str
    hungry_value: float
    thirsty_value: float
    sleepy_value: float
    boredom_value: float
    asset_value: float
    color: str
    shape: str
    caption: str


@dataclass(frozen=True)
class AiTownRoom:
    zh_name: str
    room_name: str
    level_name: str
    room_category: str
    boxes: tuple[Mapping[str, Any], ...]
    locations: tuple[tuple[float, ...], ...]


@dataclass(frozen=True)
class AiTownSnapshot:
    child_actions: tuple[ChildActionDef, ...]
    npc_action_names: tuple[str, ...]
    composite_actions: tuple[CompositeActionDef, ...]
    resources: tuple[AiTownResource, ...]
    rooms: tuple[AiTownRoom, ...]


def load_ai_town_snapshot(data_dir: Path | None = None) -> AiTownSnapshot:
    """Load raw AI-town data into typed, read-only structures."""
    root = data_dir or AI_TOWN_DIR

    child_actions_raw = _load_json(root / "ChildAction.json")
    npc_actions_raw = _load_json(root / "npc_actions.json")
    composite_actions_raw = _load_json(root / "composite_actions.json")
    resources_raw = _load_json(root / "entity_resources_with_captions.json")
    rooms_raw = _load_json(root / "room_info_with_location.json")

    child_actions = tuple(_parse_child_action(item) for item in child_actions_raw)
    npc_action_names = tuple(str(item) for item in npc_actions_raw)
    composite_actions = tuple(_parse_composite_action(item) for item in composite_actions_raw.get("actions", ()))
    resources = tuple(_parse_resource(resource_id, item) for resource_id, item in resources_raw.items())
    rooms = tuple(_parse_room(zh_name, item) for zh_name, item in rooms_raw.items())

    return AiTownSnapshot(
        child_actions=child_actions,
        npc_action_names=npc_action_names,
        composite_actions=composite_actions,
        resources=resources,
        rooms=rooms,
    )


def build_ai_town_projection(snapshot: AiTownSnapshot | None = None) -> Dict[str, Any]:
    """Project AI-town implementation data into the charter pipeline vocabulary.

    The projection is intentionally descriptive. It does not replace the
    existing hand-curated world model; it tells later stages which parts of the
    curated model are backed by implementation data and which parts are still
    synthetic or missing.
    """
    snap = snapshot or load_ai_town_snapshot()
    action_index = _build_action_index(snap)
    resource_families = _classify_resources(snap.resources)
    room_families = _classify_rooms(snap.rooms)

    return {
        "metadata": {
            "source_dir": str(AI_TOWN_DIR),
            "purpose": "Read-only projection from AI-town implementation data into TongWorld charter-pipeline vocabulary.",
            "counts": {
                "child_action_defs": len(snap.child_actions),
                "npc_action_names": len(snap.npc_action_names),
                "composite_actions": len(snap.composite_actions),
                "resources": len(snap.resources),
                "rooms": len(snap.rooms),
            },
        },
        "action_projection": {
            "canonical_action_support": _canonical_action_support(action_index),
            "raw_action_sources": {
                "child_actions": sorted(action_index["child"]),
                "npc_action_names": sorted(action_index["npc"]),
                "composite_actions": sorted(action_index["composite"]),
                "animation_atoms": sorted(action_index["animation"]),
            },
        },
        "scene_projection": {
            "room_families": room_families,
            "current_scene_support": _current_scene_support(snap.rooms, snap.resources),
        },
        "resource_projection": {
            "families": resource_families,
            "top_resource_types": _top_resource_types(snap.resources, limit=40),
        },
        "observable_projection": _observable_projection(resource_families, room_families, action_index),
        "evidence_projection": _evidence_projection(action_index),
        "pipeline_hooks": _pipeline_hooks(),
    }


def write_ai_town_projection(path: Path, snapshot: AiTownSnapshot | None = None) -> None:
    projection = build_ai_town_projection(snapshot)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(projection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_ai_town_projection(path: Path | None = None) -> Dict[str, Any]:
    """Load the persisted projection, rebuilding it when the file is absent."""
    projection_path = path or AI_TOWN_PROJECTION_PATH
    if projection_path.exists():
        return _load_json(projection_path)
    return build_ai_town_projection()


def build_ai_town_world_model(projection: Mapping[str, Any] | None = None) -> TongWorldModel:
    """Build an extended world model for AI-town-native AOG demos.

    This does not replace `world_model.json`. It creates a runtime model that
    contains both the existing abstract vocabulary and the real AI-town action,
    room, observable, and evidence names.
    """
    base = build_default_world_model()
    proj = projection or load_ai_town_projection()

    raw_actions = proj["action_projection"]["raw_action_sources"]
    canonical_actions = tuple(proj["action_projection"]["canonical_action_support"].keys())
    actions = _ordered_union(
        base.actions,
        canonical_actions,
        raw_actions["child_actions"],
        raw_actions["npc_action_names"],
        raw_actions["composite_actions"],
    )

    room_families = proj["scene_projection"]["room_families"]
    room_names = [
        room["room_name"]
        for family in room_families.values()
        for room in family["rooms"]
    ]
    room_categories = [
        room["room_category"]
        for family in room_families.values()
        for room in family["rooms"]
    ]
    zh_room_names = [
        room["zh_name"]
        for family in room_families.values()
        for room in family["rooms"]
    ]

    observables = _ordered_union(base.observables, proj["observable_projection"].keys())
    evidence_channels = _ordered_union(base.evidence_channels, proj["evidence_projection"].keys())
    scenes = _ordered_union(base.scenes, room_names, room_categories, zh_room_names)
    organization_types = _ordered_union(base.organization_types, ("ai_town_household", "ai_town_kindergarten", "ai_town_community", "ai_town_parcel_station"))

    return TongWorldModel(
        roles=base.roles,
        actions=actions,
        observables=observables,
        evidence_channels=evidence_channels,
        scenes=scenes,
        organization_types=organization_types,
    )


def build_ai_town_native_goals(path: Path | None = None) -> tuple[AtomicGoal, ...]:
    goal_path = path or (DATA_DIR / "ai_town_atomic_goals_v1.json")
    raw = _load_json(goal_path)
    return tuple(
        AtomicGoal(
            goal_id=item["goal_id"],
            name=item["name"],
            category=item["category"],
            intent=item["intent"],
            organization_type=item["organization_type"],
            scene_tags=tuple(item["scene_tags"]),
            roles=tuple(item["roles"]),
            objects=tuple(item["objects"]),
            preferred_values=dict(item["preferred_values"]),
            required_actions=tuple(item.get("required_actions", ())),
            forbidden_actions=tuple(item.get("forbidden_actions", ())),
            required_observables=tuple(item.get("required_observables", ())),
            required_evidence=tuple(item.get("required_evidence", ())),
        )
        for item in raw
    )


def _ordered_union(*items: Iterable[str]) -> tuple[str, ...]:
    seen: set[str] = set()
    merged: list[str] = []
    for group in items:
        for value in group:
            if value not in seen:
                seen.add(value)
                merged.append(value)
    return tuple(merged)


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _parse_child_action(item: Mapping[str, Any]) -> ChildActionDef:
    return ChildActionDef(
        name=str(item.get("ChildAction", "")),
        description=str(item.get("Description", "")),
        usage=str(item.get("Usage", "")),
        video=str(item.get("Video", "")),
    )


def _parse_composite_action(item: Mapping[str, Any]) -> CompositeActionDef:
    return CompositeActionDef(
        name=str(item.get("name", "")),
        description=str(item.get("description", "")),
        params=tuple(dict(param) for param in item.get("params", ())),
        animations=tuple(str(animation) for animation in item.get("animations", ())),
    )


def _parse_resource(resource_id: str, item: Mapping[str, Any]) -> AiTownResource:
    return AiTownResource(
        resource_id=resource_id,
        path=str(item.get("Path", "")),
        type=str(item.get("Type", "")),
        owl=str(item.get("owl", "")),
        food_category=str(item.get("FoodCategory", "")),
        hungry_value=_float(item.get("HungryValue")),
        thirsty_value=_float(item.get("ThirstyValue")),
        sleepy_value=_float(item.get("SleepyValue")),
        boredom_value=_float(item.get("BoredomValue")),
        asset_value=_float(item.get("AssetValue")),
        color=str(item.get("Color", "")),
        shape=str(item.get("Shape", "")),
        caption=str(item.get("caption", "")),
    )


def _parse_room(zh_name: str, item: Mapping[str, Any]) -> AiTownRoom:
    return AiTownRoom(
        zh_name=zh_name,
        room_name=str(item.get("room_name", "")),
        level_name=str(item.get("level_name", "")),
        room_category=str(item.get("room_category", "")),
        boxes=tuple(dict(box) for box in item.get("boxes", ())),
        locations=tuple(tuple(float(value) for value in location) for location in item.get("location", ())),
    )


def _float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _build_action_index(snapshot: AiTownSnapshot) -> Dict[str, set[str]]:
    return {
        "child": {action.name for action in snapshot.child_actions if action.name},
        "npc": {name for name in snapshot.npc_action_names if name},
        "composite": {action.name for action in snapshot.composite_actions if action.name},
        "animation": {
            animation
            for action in snapshot.composite_actions
            for animation in action.animations
            if animation
        },
    }


def _canonical_action_support(action_index: Mapping[str, set[str]]) -> Dict[str, Dict[str, Any]]:
    rules = {
        "MoveTo": {
            "direct": ("MoveToLocation", "MoveToObject", "MoveToComponent", "walk", "walk_to"),
            "inferred": ("TurnToLocation", "TurnToObject", "follow"),
            "note": "Movement is strongly supported by child actions and NPC action names.",
        },
        "Interact": {
            "direct": ("Interact", "OpenDoor", "CloseDoor", "TakeObject", "PutDownToLocation", "pick_up", "place", "drop"),
            "inferred": ("HandReach", "HandRelease", "switch_on", "switch_off", "open", "close"),
            "note": "Object interaction is directly backed by object, door, and hand actions.",
        },
        "Speak": {
            "direct": ("speak", "Greet", "Handshake", "Comfort", "GreetWithBow"),
            "inferred": ("WaveGoodbye", "RaiseHand", "WaveHand", "NodHead", "ShakeHead"),
            "note": "Social expression is backed by NPC action names and composite actions.",
        },
        "Trade": {
            "direct": ("ItemExchange",),
            "inferred": ("TakeObject", "HandRelease", "HandBack", "pick_up", "place", "drop"),
            "note": "Exchange exists, but price/payment/contract state is not explicit.",
        },
        "Craft": {
            "direct": ("SliceFood", "TrySlicingFood", "PourWater", "cut", "pour"),
            "inferred": ("Interact",),
            "note": "Preparation actions exist; general crafting recipes are not explicit.",
        },
        "Deliver": {
            "direct": (),
            "inferred": ("MoveToObject", "MoveToLocation", "TakeObject", "PutDownToLocation", "ItemExchange", "place", "drop"),
            "note": "Delivery can be modeled as carry + move + handoff, but there is no named Deliver primitive.",
        },
        "Patrol": {
            "direct": (),
            "inferred": ("walk", "walk_to", "InspectSurroundings", "LookAtLocationWithDuration"),
            "note": "Patrol is inferable from movement and inspection, not directly encoded.",
        },
        "CheckIn": {
            "direct": (),
            "inferred": ("MoveToLocation", "MoveToObject", "room_presence_log"),
            "note": "Check-in is not an action primitive; it should be derived from room presence or a future event log.",
        },
        "CheckOut": {
            "direct": (),
            "inferred": ("MoveToLocation", "room_presence_log"),
            "note": "Check-out is not an action primitive; it should be derived from leaving a room or explicit future log.",
        },
        "Harvest": {
            "direct": (),
            "inferred": ("TakeObject", "pick_up"),
            "note": "Harvest is not directly present; current assets support taking food objects, not crop ownership.",
        },
        "SignContract": {
            "direct": (),
            "inferred": (),
            "note": "No contract state/action is visible in this AI-town data slice.",
        },
        "PublishTask": {
            "direct": (),
            "inferred": (),
            "note": "No task board or task-publication action is visible in this AI-town data slice.",
        },
    }
    all_actions = set().union(*action_index.values())
    support: Dict[str, Dict[str, Any]] = {}
    for canonical, rule in rules.items():
        direct = tuple(name for name in rule["direct"] if name in all_actions)
        inferred = tuple(name for name in rule["inferred"] if name in all_actions or name.endswith("_log"))
        if direct:
            status = "direct"
        elif inferred:
            status = "inferred"
        else:
            status = "missing"
        support[canonical] = {
            "status": status,
            "direct_sources": direct,
            "inferred_sources": inferred,
            "note": rule["note"],
        }
    return support


def _classify_rooms(rooms: Sequence[AiTownRoom]) -> Dict[str, Dict[str, Any]]:
    family_rules = {
        "delivery_station": {"categories": {"parcelRoom"}, "rooms": []},
        "learning_and_public_activity": {"categories": {"readingRoom", "activityRoom", "meetingRoom", "chessRoom", "studyRoom", "lobby", "toyRoom"}, "rooms": []},
        "food_service": {"categories": {"diningRoom", "kitchen"}, "rooms": []},
        "private_living": {"categories": {"bedroom", "babyRoom", "livingRoom", "bathroom", "womenRoom", "mensRoom", "cloakroom"}, "rooms": []},
        "storage_and_utility": {"categories": {"storeRoom", "garage", "laundryRoom", "officeRoom"}, "rooms": []},
        "movement_boundary": {"categories": {"porch", "balcony"}, "rooms": []},
        "health_and_sport": {"categories": {"gym"}, "rooms": []},
    }
    for room in rooms:
        for family in family_rules.values():
            if room.room_category in family["categories"]:
                family["rooms"].append(
                    {
                        "zh_name": room.zh_name,
                        "room_name": room.room_name,
                        "room_category": room.room_category,
                        "level_name": room.level_name,
                        "box_count": len(room.boxes),
                    }
                )
                break
    return {
        name: {
            "categories": sorted(value["categories"]),
            "rooms": value["rooms"],
        }
        for name, value in family_rules.items()
    }


def _current_scene_support(rooms: Sequence[AiTownRoom], resources: Sequence[AiTownResource]) -> Dict[str, Dict[str, Any]]:
    room_by_category: Dict[str, list[str]] = defaultdict(list)
    for room in rooms:
        room_by_category[room.room_category].append(room.zh_name)
    resource_types = {resource.type.lower() for resource in resources}
    resource_owls = {resource.owl.lower() for resource in resources}

    return {
        "restaurant": {
            "status": "partial",
            "rooms": sorted(room_by_category.get("diningRoom", []) + room_by_category.get("kitchen", [])),
            "note": "AI-town has dining/kitchen spaces, but not a named restaurant organization or shift system.",
        },
        "farm": {
            "status": "missing",
            "rooms": [],
            "note": "No farm room or cultivation plot is present in this data slice.",
        },
        "shop": {
            "status": "object_only" if {"cashregister", "cash register"} & resource_types or "cashregister" in resource_owls else "missing",
            "rooms": [],
            "note": "Cash-register assets exist, but no shop room or transaction state is explicit.",
        },
        "public_square": {
            "status": "partial",
            "rooms": sorted(
                room_by_category.get("lobby", [])
                + room_by_category.get("activityRoom", [])
                + room_by_category.get("meetingRoom", [])
                + room_by_category.get("readingRoom", [])
            ),
            "note": "Shared rooms can stand in for public/community spaces.",
        },
        "territory_border": {
            "status": "object_only",
            "rooms": sorted(room_by_category.get("porch", []) + room_by_category.get("balcony", [])),
            "note": "Door/fence/wall/porch/balcony data can support boundary reasoning, but no ownership boundary graph is present.",
        },
    }


def _classify_resources(resources: Sequence[AiTownResource]) -> Dict[str, Dict[str, Any]]:
    rules = {
        "consumable_food": lambda r: r.food_category != "None" or r.hungry_value > 0,
        "hydration_source": lambda r: r.thirsty_value > 0 or _contains_any(r, ("water", "drink", "coffee", "milk", "cup")),
        "rest_resource": lambda r: r.sleepy_value > 0 or _contains_any(r, ("bed", "sofa", "pillow")),
        "play_learning_resource": lambda r: r.boredom_value > 0 or _contains_any(r, ("toy", "book", "tv", "game", "basketball")),
        "exchange_delivery_object": lambda r: _contains_any(r, ("package", "cashregister", "basket", "box", "bag")),
        "boundary_access_object": lambda r: _contains_any(r, ("door", "fence", "wall", "window", "curtain")),
        "tool_equipment": lambda r: _contains_any(r, ("tool", "machine", "stove", "oven", "keyboard", "computer")),
        "hygiene_health_resource": lambda r: _contains_any(r, ("bath", "toilet", "wash", "towel", "mask", "stethoscope")),
    }
    families: Dict[str, Dict[str, Any]] = {}
    for family, predicate in rules.items():
        matches = [resource for resource in resources if predicate(resource)]
        type_counts = Counter(resource.type for resource in matches)
        families[family] = {
            "count": len(matches),
            "top_types": [{"type": name, "count": count} for name, count in type_counts.most_common(12)],
            "examples": [_resource_example(resource) for resource in matches[:10]],
        }
    return families


def _contains_any(resource: AiTownResource, needles: Iterable[str]) -> bool:
    haystack = " ".join(
        (
            resource.resource_id,
            resource.path,
            resource.type,
            resource.owl,
            resource.caption,
        )
    ).lower()
    return any(needle.lower() in haystack for needle in needles)


def _resource_example(resource: AiTownResource) -> Dict[str, Any]:
    return {
        "resource_id": resource.resource_id,
        "type": resource.type,
        "owl": resource.owl,
        "caption": resource.caption,
    }


def _top_resource_types(resources: Sequence[AiTownResource], limit: int) -> list[Dict[str, Any]]:
    counts = Counter(resource.type for resource in resources)
    return [{"type": name, "count": count} for name, count in counts.most_common(limit)]


def _observable_projection(
    resource_families: Mapping[str, Mapping[str, Any]],
    room_families: Mapping[str, Mapping[str, Any]],
    action_index: Mapping[str, set[str]],
) -> Dict[str, Dict[str, Any]]:
    all_actions = set().union(*action_index.values())
    return {
        "position": {
            "status": "direct",
            "source": "room_info_with_location boxes/location plus MoveTo actions",
            "pipeline_use": "Scope, Trigger, territory/boundary checks, room-presence-derived attendance.",
        },
        "room_presence": {
            "status": "direct_if_runtime_logs_positions",
            "source": f"{sum(len(item['rooms']) for item in room_families.values())} classified room entries",
            "pipeline_use": "Can replace weak fictional check-in with spatial presence evidence.",
        },
        "object_possession": {
            "status": "inferred",
            "source": "TakeObject, PutDownToLocation, HandRelease, pick_up/place/drop",
            "pipeline_use": "Property, delivery handoff, exchange, shared-object use.",
        },
        "object_state": {
            "status": "inferred",
            "source": "OpenDoor, CloseDoor, Interact, switch_on/switch_off",
            "pipeline_use": "Access boundary, room/device use, safety constraints.",
        },
        "need_state_delta": {
            "status": "direct_from_resource_affordances",
            "source": "HungryValue, ThirstyValue, SleepyValue, BoredomValue fields",
            "pipeline_use": "CUV V0 grounding: food, water, sleep, health/play pressure.",
        },
        "resource_affordance": {
            "status": "direct",
            "source": f"{sum(item['count'] for item in resource_families.values())} family memberships across resources",
            "pipeline_use": "Atomic-goal induction and object vocabulary selection.",
        },
        "social_interaction_event": {
            "status": "direct" if {"speak", "Greet", "Handshake", "Comfort"} & all_actions else "missing",
            "source": "npc_actions and composite_actions",
            "pipeline_use": "Social commitment, comfort, conflict de-escalation, reporting.",
        },
    }


def _evidence_projection(action_index: Mapping[str, set[str]]) -> Dict[str, Dict[str, Any]]:
    all_actions = set().union(*action_index.values())
    return {
        "movement_log": {
            "status": "derivable",
            "backing": sorted(name for name in all_actions if name.startswith("MoveTo") or name in {"walk", "walk_to"})[:12],
        },
        "room_presence_log": {
            "status": "derivable",
            "backing": ["room_info boxes/location", "MoveToLocation", "MoveToObject", "walk_to"],
        },
        "state_log": {
            "status": "derivable",
            "backing": ["resource affordance values", "EatOrDrink", "SleepDown", "SleepUp", "ExpressFatigue"],
        },
        "object_interaction_log": {
            "status": "derivable",
            "backing": sorted({"TakeObject", "PutDownToLocation", "HandRelease", "Interact"} & all_actions),
        },
        "social_graph_log": {
            "status": "partial",
            "backing": sorted({"speak", "Greet", "Handshake", "Comfort", "ItemExchange"} & all_actions),
        },
        "task_log": {
            "status": "missing",
            "backing": [],
        },
        "contract_log": {
            "status": "missing",
            "backing": [],
        },
        "owner_log": {
            "status": "missing",
            "backing": [],
        },
        "checkin_log": {
            "status": "derivable_not_native",
            "backing": ["room_presence event at configured location/time"],
        },
        "checkout_log": {
            "status": "derivable_not_native",
            "backing": ["room exit event at configured location/time"],
        },
        "patrol_report": {
            "status": "missing",
            "backing": [],
        },
    }


def _pipeline_hooks() -> Dict[str, Dict[str, str]]:
    return {
        "atomic_goal_library": {
            "hook": "Use room/resource/action evidence to generate new AI-town-native atomic goals.",
            "example": "parcelRoom + package + ItemExchange => parcel handoff / pickup-room boundary goals.",
        },
        "environment_constraints": {
            "hook": "Replace abstract W=(R,A,O,E,S) with AI-town-backed action/room/resource support annotations.",
            "example": "Exec(g,W) can distinguish native action support from inferred support.",
        },
        "candidate_generation": {
            "hook": "Add a generator that emits candidates from AI-town actions, rooms, resource families, and evidence logs.",
            "example": "For delivery goals, prefer MoveToLocation + TakeObject + PutDownToLocation + room_presence evidence.",
        },
        "aog_scoring": {
            "hook": "Add a real-data grounding feature to scoring instead of only string membership in world_model.json.",
            "example": "Give lower score to Harvest if only inferred through TakeObject and no owner/crop plot exists.",
        },
        "mcmc_search": {
            "hook": "Use missing-real-data penalties to bias proposals toward executable and observable structures.",
            "example": "If contract_log is missing, prefer room/action/object evidence over contract-heavy clauses.",
        },
        "llm_rendering": {
            "hook": "Render clauses using AI-town-native scenes and objects, not only farm/shop/restaurant abstractions.",
            "example": "Use 快递站、幼儿园餐厅、阅览室、玩具房 as concrete places.",
        },
    }
