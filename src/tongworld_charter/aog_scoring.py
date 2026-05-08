from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Tuple

from .aog_assembly import AssemblyResult, assemble_initial_aog
from .ai_town_adapter import load_ai_town_projection
from .charter_aog import CharterAOG, NodeKind, SlotType
from .representations import AtomicGoal, cosine_like_similarity
from .scoring import ACTION_ALIASES
from .world_model import TongWorldModel


@dataclass
class AOGScoreBreakdown:
    total: float
    goal_alignment: float
    world_grounding: float
    executability: float
    procedural: float
    value_alignment: float
    compatibility: float
    hard_constraints_ok: bool
    violations: Tuple[str, ...]


@dataclass
class AiTownAOGScoreBreakdown:
    total: float
    base: AOGScoreBreakdown
    real_data_grounding: float
    direct_support: int
    inferred_support: int
    missing_support: int
    support_notes: Tuple[str, ...]
    hard_constraints_ok: bool
    violations: Tuple[str, ...]


def _payloads(graph: CharterAOG, slot_type: SlotType) -> Tuple[str, ...]:
    return tuple(
        node.label
        for node in graph.nodes.values()
        if node.slot_type == slot_type and node.kind == NodeKind.TERMINAL
    )


def _all_action_like_payloads(graph: CharterAOG) -> Tuple[str, ...]:
    slot_types = (
        SlotType.REQUIRED_ACTION,
        SlotType.FORBIDDEN_ACTION,
        SlotType.EVENT_TRIGGER,
        SlotType.TIME_TRIGGER,
        SlotType.STATE_TRIGGER,
    )
    items: List[str] = []
    for slot in slot_types:
        items.extend(_payloads(graph, slot))
    return tuple(items)


def _compatibility_score(goal: AtomicGoal, graph: CharterAOG) -> float:
    score = 0.0
    checks = 0

    triggers = set(_payloads(graph, SlotType.EVENT_TRIGGER) + _payloads(graph, SlotType.TIME_TRIGGER) + _payloads(graph, SlotType.STATE_TRIGGER))
    evidence = set(_payloads(graph, SlotType.EVIDENCE_ATOM))
    required_actions = set(_payloads(graph, SlotType.REQUIRED_ACTION))
    forbidden_actions = set(_payloads(graph, SlotType.FORBIDDEN_ACTION))
    exceptions = set(_payloads(graph, SlotType.EXCEPTION))
    appeals = set(_payloads(graph, SlotType.APPEAL))
    enforcement = set(_payloads(graph, SlotType.ENFORCEMENT))
    parameters = graph.parameters

    if goal.goal_id.startswith("AITOWN-"):
        checks += 1
        score += 1.0 if any(any(scene in trigger for scene in goal.scene_tags) or "AI-town scene" in trigger for trigger in triggers) else 0.0
        checks += 1
        score += 1.0 if evidence else 0.0
        checks += 1
        score += 1.0 if any(
            evidence_name in evidence
            for evidence_name in ("room_presence_log", "object_interaction_log", "movement_log", "state_log", "social_graph_log")
        ) else 0.0
        checks += 1
        score += 1.0 if required_actions or forbidden_actions else 0.0
        checks += 1
        score += 1.0 if appeals and enforcement else 0.0
        return score / max(1, checks)

    if goal.category == "attendance":
        checks += 1
        score += 1.0 if any("shift" in trigger.lower() or "window" in trigger.lower() for trigger in triggers) else 0.0
        checks += 1
        score += 1.0 if {"checkin_log", "checkout_log"}.issubset(evidence) else 0.0
        checks += 1
        score += 1.0 if any("CheckIn" in action for action in required_actions) and any("CheckOut" in action for action in required_actions) else 0.0
        checks += 1
        score += 1.0 if any("medical" in ex.lower() or "reassignment" in ex.lower() for ex in exceptions) else 0.0
        if "trigger_window_minutes" in parameters:
            checks += 1
            score += 1.0 if parameters["trigger_window_minutes"] in {"5", "10", "15"} else 0.0

    elif goal.category == "property":
        checks += 1
        score += 1.0 if any("owned" in trigger.lower() or "owner" in trigger.lower() or "area" in trigger.lower() for trigger in triggers) else 0.0
        checks += 1
        score += 1.0 if ("owner_log" in evidence or "owner" in evidence) and ("patrol_report" in evidence or "position" in evidence) else 0.0
        checks += 1
        score += 1.0 if any("Harvest" in action for action in forbidden_actions) else 0.0
        checks += 1
        score += 1.0 if any("compensate" in item.lower() or "return goods" in item.lower() for item in enforcement) else 0.0
        if "owner_claim_review_hours" in parameters:
            checks += 1
            score += 1.0 if parameters["owner_claim_review_hours"] in {"12", "24"} else 0.0

    elif goal.category == "task_execution":
        checks += 1
        score += 1.0 if any("accepted" in trigger.lower() or "contract" in trigger.lower() for trigger in triggers) else 0.0
        checks += 1
        score += 1.0 if {"task_log", "contract_log"}.issubset(evidence) or {"task_status", "contract_status"}.issubset(evidence) else 0.0
        checks += 1
        score += 1.0 if any("Deliver" in action for action in required_actions) else 0.0
        checks += 1
        score += 1.0 if any("review" in item.lower() for item in appeals) else 0.0
        if "delivery_deadline_hours" in parameters:
            checks += 1
            score += 1.0 if parameters["delivery_deadline_hours"] in {"6", "12", "24"} else 0.0

    checks += 1
    score += 1.0 if appeals and enforcement else 0.0
    if "appeal_window_hours" in parameters:
        checks += 1
        score += 1.0 if parameters["appeal_window_hours"] in {"24", "48"} else 0.0
    if "repeat_violation_threshold" in parameters:
        checks += 1
        score += 1.0 if parameters["repeat_violation_threshold"] in {"2", "3"} else 0.0

    return score / max(1, checks)


def score_aog(goal: AtomicGoal, graph: CharterAOG, world: TongWorldModel) -> AOGScoreBreakdown:
    violations: List[str] = []

    required_payloads = _payloads(graph, SlotType.REQUIRED_ACTION)
    forbidden_payloads = _payloads(graph, SlotType.FORBIDDEN_ACTION)

    covered_actions = 0
    for action in goal.required_actions:
        if any(action in payload for payload in required_payloads):
            covered_actions += 1
        else:
            violations.append(f"missing required action in AOG: {action}")

    covered_forbidden = 0
    for action in goal.forbidden_actions:
        if any(action in payload for payload in forbidden_payloads):
            covered_forbidden += 1
        else:
            violations.append(f"missing forbidden action in AOG: {action}")

    denom = max(1, len(goal.required_actions) + len(goal.forbidden_actions))
    goal_alignment = (covered_actions + covered_forbidden) / denom
    if not goal.required_actions and not goal.forbidden_actions:
        goal_alignment = 1.0

    grounding_hits = 0
    grounding_total = 0

    for observable in goal.required_observables:
        grounding_total += 1
        if world.supports_observable(observable):
            grounding_hits += 1
        else:
            violations.append(f"unsupported observable in goal: {observable}")

    evidence_payloads = _payloads(graph, SlotType.EVIDENCE_ATOM)
    for evidence in evidence_payloads:
        grounding_total += 1
        if world.supports_evidence(evidence) or world.supports_observable(evidence):
            grounding_hits += 1
        else:
            violations.append(f"unsupported evidence atom in AOG: {evidence}")

    role_payloads = _payloads(graph, SlotType.ROLE_SET)
    for role in role_payloads:
        grounding_total += 1
        if world.supports_role(role):
            grounding_hits += 1
        else:
            violations.append(f"unsupported role in AOG: {role}")

    scene_payloads = _payloads(graph, SlotType.SCENE_SET)
    for scene in scene_payloads:
        grounding_total += 1
        if world.supports_scene(scene):
            grounding_hits += 1
        else:
            violations.append(f"unsupported scene in AOG: {scene}")

    world_grounding = grounding_hits / max(1, grounding_total)

    executable_hits = 0
    executable_total = 0
    for payload in _all_action_like_payloads(graph):
        executable_total += 1
        lowered = payload.lower()
        grounded = any(action in payload for action in world.actions)
        if not grounded:
            grounded = any(alias in lowered and action in world.actions for alias, action in ACTION_ALIASES.items())
        if grounded:
            executable_hits += 1
        else:
            violations.append(f"action-like payload not grounded in TongWorld primitives: {payload}")
    executability = executable_hits / max(1, executable_total)

    has_exception = bool(_payloads(graph, SlotType.EXCEPTION))
    has_enforcement = bool(_payloads(graph, SlotType.ENFORCEMENT))
    has_appeal = bool(_payloads(graph, SlotType.APPEAL))
    procedural = (float(has_exception) + float(has_enforcement) + float(has_appeal)) / 3.0
    if not has_exception:
        violations.append("missing exception branch in AOG")
    if not has_enforcement:
        violations.append("missing enforcement branch in AOG")
    if not has_appeal:
        violations.append("missing appeal branch in AOG")

    value_alignment = (cosine_like_similarity(goal.preferred_values, graph.value_vector) + 1.0) / 2.0
    compatibility = _compatibility_score(goal, graph)

    hard_constraints_ok = goal_alignment >= 0.99 and world_grounding >= 0.60 and executability >= 0.60
    total = (
        0.24 * goal_alignment
        + 0.20 * world_grounding
        + 0.16 * executability
        + 0.12 * procedural
        + 0.14 * value_alignment
        + 0.14 * compatibility
    )
    if not hard_constraints_ok:
        total -= 0.20

    return AOGScoreBreakdown(
        total=total,
        goal_alignment=goal_alignment,
        world_grounding=world_grounding,
        executability=executability,
        procedural=procedural,
        value_alignment=value_alignment,
        compatibility=compatibility,
        hard_constraints_ok=hard_constraints_ok,
        violations=tuple(violations),
    )


def format_aog_breakdown(breakdown: AOGScoreBreakdown) -> str:
    body = (
        f"total={breakdown.total:.3f}, goal={breakdown.goal_alignment:.3f}, "
        f"ground={breakdown.world_grounding:.3f}, exec={breakdown.executability:.3f}, "
        f"proc={breakdown.procedural:.3f}, value={breakdown.value_alignment:.3f}, compat={breakdown.compatibility:.3f}, "
        f"hard_ok={breakdown.hard_constraints_ok}"
    )
    if breakdown.violations:
        body += "\n  violations: " + "; ".join(breakdown.violations)
    return body


def assemble_and_score(goal: AtomicGoal, world: TongWorldModel) -> Tuple[AssemblyResult, AOGScoreBreakdown]:
    result = assemble_initial_aog(goal, world)
    breakdown = score_aog(goal, result.graph, world)
    return result, breakdown


def score_aog_with_ai_town(
    goal: AtomicGoal,
    graph: CharterAOG,
    world: TongWorldModel,
    projection: Mapping[str, Any] | None = None,
) -> AiTownAOGScoreBreakdown:
    proj = projection or load_ai_town_projection()
    base = score_aog(goal, graph, world)
    real_score, direct, inferred, missing, notes = _real_data_grounding(goal, graph, proj)
    total = min(1.0, max(0.0, 0.78 * base.total + 0.22 * real_score))
    violations = list(base.violations)
    if missing:
        violations.append(f"{missing} AOG payload(s) lack AI-town implementation support")
    hard_constraints_ok = base.hard_constraints_ok and real_score >= 0.50
    return AiTownAOGScoreBreakdown(
        total=total,
        base=base,
        real_data_grounding=real_score,
        direct_support=direct,
        inferred_support=inferred,
        missing_support=missing,
        support_notes=tuple(notes),
        hard_constraints_ok=hard_constraints_ok,
        violations=tuple(violations),
    )


def format_ai_town_breakdown(breakdown: AiTownAOGScoreBreakdown) -> str:
    body = (
        f"total={breakdown.total:.3f}, base={breakdown.base.total:.3f}, "
        f"real={breakdown.real_data_grounding:.3f}, direct={breakdown.direct_support}, "
        f"inferred={breakdown.inferred_support}, missing={breakdown.missing_support}, "
        f"hard_ok={breakdown.hard_constraints_ok}"
    )
    if breakdown.violations:
        body += "\n  violations: " + "; ".join(breakdown.violations)
    if breakdown.support_notes:
        body += "\n  support: " + "; ".join(breakdown.support_notes[:8])
    return body


def _real_data_grounding(
    goal: AtomicGoal,
    graph: CharterAOG,
    projection: Mapping[str, Any],
) -> tuple[float, int, int, int, list[str]]:
    direct = 0
    inferred = 0
    missing = 0
    weighted = 0.0
    total = 0
    notes: list[str] = []

    checks: list[tuple[str, str, float, str]] = []
    for payload in _all_action_like_payloads(graph):
        checks.append(_action_support(payload, projection))
    for payload in _payloads(graph, SlotType.SCENE_SET):
        checks.append(_scene_support(payload, projection))
    for payload in _payloads(graph, SlotType.OBJECT_SET):
        checks.append(_resource_support(payload, projection))
    for payload in _payloads(graph, SlotType.EVIDENCE_ATOM):
        checks.append(_evidence_support(payload, projection))
    for observable in goal.required_observables:
        checks.append(_observable_support(observable, projection))
    for slot_type in (SlotType.EXCEPTION, SlotType.ENFORCEMENT, SlotType.APPEAL):
        for payload in _payloads(graph, slot_type):
            checks.append(_procedure_support(payload, projection))

    for payload, level, score, note in checks:
        total += 1
        weighted += score
        if level == "direct":
            direct += 1
        elif level == "missing":
            missing += 1
        else:
            inferred += 1
        if len(notes) < 12:
            notes.append(f"{payload}={level} ({note})")

    if total == 0:
        return 0.0, direct, inferred, missing, notes
    return weighted / total, direct, inferred, missing, notes


def _action_support(payload: str, projection: Mapping[str, Any]) -> tuple[str, str, float, str]:
    support = projection["action_projection"]["canonical_action_support"]
    raw = projection["action_projection"]["raw_action_sources"]
    raw_actions = set(raw["child_actions"]) | set(raw["npc_action_names"]) | set(raw["composite_actions"])
    lowered = payload.lower()

    if "ai-town scene" in lowered or "actor enters" in lowered:
        scene_payload = payload.split("AI-town scene", 1)[-1].strip() if "AI-town scene" in payload else payload
        scene_items = [item.strip() for item in scene_payload.split(",") if item.strip()]
        scene_checks = [_scene_support(item, projection) for item in scene_items] or [_scene_support(scene_payload, projection)]
        if any(level == "direct" for _, level, _, _ in scene_checks):
            note = next(note for _, level, _, note in scene_checks if level == "direct")
            return payload, "direct", 1.0, f"scene trigger: {note}"
        if any(level == "inferred" for _, level, _, _ in scene_checks):
            score = max(score for _, level, score, _ in scene_checks if level == "inferred")
            note = next(note for _, level, _, note in scene_checks if level == "inferred")
            return payload, "inferred", score, f"scene trigger: {note}"
        return payload, "missing", 0.0, "scene trigger: no room or scene support"

    for canonical, item in support.items():
        if canonical.lower() in lowered:
            return _support_tuple(payload, item["status"], f"canonical action {canonical}")
        for direct in item["direct_sources"]:
            if str(direct).lower() in lowered:
                return payload, "direct", 1.0, f"raw/direct action {direct}"
        for inferred in item["inferred_sources"]:
            if str(inferred).lower() in lowered:
                return payload, "inferred", 0.65, f"inferred action source {inferred}"
    for action in raw_actions:
        if action.lower() in lowered:
            return payload, "direct", 1.0, f"raw AI-town action {action}"
    return payload, "missing", 0.0, "no action support"


def _scene_support(payload: str, projection: Mapping[str, Any]) -> tuple[str, str, float, str]:
    lowered = payload.lower()
    for family_name, family in projection["scene_projection"]["room_families"].items():
        for room in family["rooms"]:
            if lowered in {room["room_name"].lower(), room["room_category"].lower(), room["zh_name"].lower()}:
                return payload, "direct", 1.0, f"room family {family_name}"
    current = projection["scene_projection"]["current_scene_support"].get(payload)
    if current is not None:
        status = current["status"]
        if status == "partial":
            return payload, "inferred", 0.65, "legacy scene partially supported by AI-town rooms"
        if status == "object_only":
            return payload, "inferred", 0.45, "legacy scene supported by objects/boundaries only"
        return payload, "missing", 0.0, "legacy scene missing"
    return payload, "missing", 0.0, "no room or scene support"


def _resource_support(payload: str, projection: Mapping[str, Any]) -> tuple[str, str, float, str]:
    lowered = payload.lower()
    families = projection["resource_projection"]["families"]
    for family_name in _sorted_resource_families(families):
        family = families[family_name]
        if family_name.lower() in lowered:
            return payload, "direct", 1.0, f"resource family {family_name}"
        for top in family["top_types"]:
            if str(top["type"]).lower() in lowered:
                return payload, "direct", 1.0, f"resource type {top['type']}"
        for example in family["examples"]:
            if str(example["type"]).lower() in lowered or str(example["owl"]).lower() in lowered:
                return payload, "direct", 1.0, f"resource example {example['resource_id']}"
    top_types = {item["type"].lower() for item in projection["resource_projection"]["top_resource_types"]}
    if any(item in lowered for item in top_types):
        return payload, "direct", 1.0, "top resource type"
    scene_payload = payload.split()[0]
    _, scene_level, scene_score, scene_note = _scene_support(scene_payload, projection)
    if scene_level != "missing":
        return payload, scene_level, scene_score, f"room-as-object: {scene_note}"
    return payload, "missing", 0.0, "no resource support"


def _sorted_resource_families(families: Mapping[str, Any]) -> list[str]:
    priority = {
        "boundary_access_object": 0,
        "exchange_delivery_object": 1,
        "consumable_food": 2,
        "hydration_source": 3,
        "rest_resource": 4,
        "tool_equipment": 5,
        "hygiene_health_resource": 6,
        "play_learning_resource": 7,
    }
    return sorted(families.keys(), key=lambda item: priority.get(item, 99))


def _evidence_support(payload: str, projection: Mapping[str, Any]) -> tuple[str, str, float, str]:
    lowered = payload.lower()
    for evidence, item in projection["evidence_projection"].items():
        if evidence.lower() in lowered:
            return _status_support(payload, item["status"], f"evidence {evidence}")
    observable_payload, observable_level, observable_score, observable_note = _observable_support(payload, projection)
    if observable_level != "missing":
        return observable_payload, observable_level, observable_score, observable_note
    return payload, "missing", 0.0, "no evidence support"


def _observable_support(payload: str, projection: Mapping[str, Any]) -> tuple[str, str, float, str]:
    lowered = payload.lower()
    for observable, item in projection["observable_projection"].items():
        if observable.lower() in lowered:
            return _status_support(payload, item["status"], f"observable {observable}")
    return payload, "missing", 0.0, "no observable support"


def _procedure_support(payload: str, projection: Mapping[str, Any]) -> tuple[str, str, float, str]:
    lowered = payload.lower()
    evidence_hits = [
        _evidence_support(evidence, projection)
        for evidence in projection["evidence_projection"]
        if evidence.lower() in lowered
    ]
    observable_hits = [
        _observable_support(observable, projection)
        for observable in projection["observable_projection"]
        if observable.lower() in lowered
    ]
    hits = [item for item in evidence_hits + observable_hits if item[1] != "missing"]
    if hits:
        if any(level == "direct" for _, level, _, _ in hits):
            note = next(note for _, level, _, note in hits if level == "direct")
            return payload, "direct", 1.0, f"procedure backed by {note}"
        score = max(score for _, _, score, _ in hits)
        note = next(note for _, _, _, note in hits)
        return payload, "inferred", score, f"procedure backed by {note}"

    if "restore" in lowered and ("object" in lowered or "room" in lowered or "state" in lowered):
        return payload, "inferred", 0.65, "procedure can be checked through object_state or room_presence"
    if any(term in lowered for term in ("contract", "owner", "patrol", "task board", "review board")):
        return payload, "missing", 0.0, "procedure refers to governance data not present in AI-town fields"
    return payload, "inferred", 0.45, "procedure is policy-level text with no direct field dependency"


def _support_tuple(payload: str, status: str, note: str) -> tuple[str, str, float, str]:
    if status == "direct":
        return payload, "direct", 1.0, note
    if status == "inferred":
        return payload, "inferred", 0.65, note
    if status == "object_only":
        return payload, "inferred", 0.45, note
    if status == "partial":
        return payload, "inferred", 0.60, note
    return payload, "missing", 0.0, note


def _status_support(payload: str, status: str, note: str) -> tuple[str, str, float, str]:
    if status in {"direct", "derivable", "direct_from_resource_affordances"}:
        return payload, "direct", 1.0, note
    if status in {"inferred", "partial", "derivable_not_native", "direct_if_runtime_logs_positions"}:
        return payload, "inferred", 0.65, note
    return payload, "missing", 0.0, note
