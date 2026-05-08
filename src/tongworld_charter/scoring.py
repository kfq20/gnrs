from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from .representations import AtomicGoal, ClauseGraph, VALUE_DIMENSIONS, cosine_like_similarity
from .world_model import TongWorldModel


ACTION_ALIASES = {
    "harvest": "Harvest",
    "deliver": "Deliver",
    "check in": "CheckIn",
    "check out": "CheckOut",
    "speak": "Speak",
    "trade": "Trade",
    "patrol": "Patrol",
    "move": "MoveTo",
    "craft": "Craft",
    "interact": "Interact",
}


@dataclass
class ScoreBreakdown:
    total: float
    goal_alignment: float
    world_grounding: float
    executability: float
    procedural: float
    value_alignment: float
    hard_constraints_ok: bool
    violations: Tuple[str, ...]


WEIGHTS: Dict[str, float] = {
    "goal_alignment": 0.28,
    "world_grounding": 0.24,
    "executability": 0.18,
    "procedural": 0.14,
    "value_alignment": 0.16,
}


def score_clause(goal: AtomicGoal, clause: ClauseGraph, world: TongWorldModel) -> ScoreBreakdown:
    violations = []

    required = set(goal.required_actions)
    clause_required = set(clause.node_payloads("required_action"))
    covered_actions = 0
    for action in required:
        if any(action in payload for payload in clause_required):
            covered_actions += 1
        else:
            violations.append(f"missing required action: {action}")

    forbidden = set(goal.forbidden_actions)
    clause_forbidden = set(clause.node_payloads("forbidden_action"))
    covered_forbidden = 0
    for action in forbidden:
        if any(action in payload for payload in clause_forbidden):
            covered_forbidden += 1
        else:
            violations.append(f"missing forbidden action: {action}")

    denom = max(1, len(required) + len(forbidden))
    goal_alignment = (covered_actions + covered_forbidden) / denom
    if not required and not forbidden:
        goal_alignment = 1.0

    grounding_hits = 0
    grounding_total = 0
    for observable in goal.required_observables:
        grounding_total += 1
        if world.supports_observable(observable):
            grounding_hits += 1
        else:
            violations.append(f"unsupported observable in goal: {observable}")
    for evidence in clause.node_payloads("evidence"):
        grounding_total += 1
        if world.supports_evidence(evidence) or world.supports_observable(evidence):
            grounding_hits += 1
        else:
            violations.append(f"unsupported evidence channel: {evidence}")
    world_grounding = grounding_hits / max(1, grounding_total)

    executable_hits = 0
    executable_total = len(clause.node_payloads("required_action")) + len(clause.node_payloads("forbidden_action"))
    for payload in clause.node_payloads("required_action") + clause.node_payloads("forbidden_action"):
        lowered = payload.lower()
        grounded = any(action in payload for action in world.actions)
        if not grounded:
            grounded = any(alias in lowered and action in world.actions for alias, action in ACTION_ALIASES.items())
        if grounded:
            executable_hits += 1
        else:
            violations.append(f"action not grounded in TongWorld primitives: {payload}")
    executability = executable_hits / max(1, executable_total)

    has_exception = bool(clause.node_payloads("exception"))
    has_enforcement = bool(clause.node_payloads("enforcement"))
    has_appeal = bool(clause.node_payloads("appeal"))
    procedural = (float(has_exception) + float(has_enforcement) + float(has_appeal)) / 3.0
    if not has_exception:
        violations.append("missing exception path")
    if not has_enforcement:
        violations.append("missing enforcement path")
    if not has_appeal:
        violations.append("missing appeal path")

    value_alignment = (cosine_like_similarity(goal.preferred_values, clause.value_vector) + 1.0) / 2.0

    hard_constraints_ok = goal_alignment >= 0.99 and world_grounding >= 0.60 and executability >= 0.60
    total = (
        WEIGHTS["goal_alignment"] * goal_alignment
        + WEIGHTS["world_grounding"] * world_grounding
        + WEIGHTS["executability"] * executability
        + WEIGHTS["procedural"] * procedural
        + WEIGHTS["value_alignment"] * value_alignment
    )
    if not hard_constraints_ok:
        total -= 0.20

    return ScoreBreakdown(
        total=total,
        goal_alignment=goal_alignment,
        world_grounding=world_grounding,
        executability=executability,
        procedural=procedural,
        value_alignment=value_alignment,
        hard_constraints_ok=hard_constraints_ok,
        violations=tuple(violations),
    )


def format_breakdown(breakdown: ScoreBreakdown) -> str:
    body = (
        f"total={breakdown.total:.3f}, goal={breakdown.goal_alignment:.3f}, "
        f"ground={breakdown.world_grounding:.3f}, exec={breakdown.executability:.3f}, "
        f"proc={breakdown.procedural:.3f}, value={breakdown.value_alignment:.3f}, "
        f"hard_ok={breakdown.hard_constraints_ok}"
    )
    if breakdown.violations:
        body += "\n  violations: " + "; ".join(breakdown.violations)
    return body
