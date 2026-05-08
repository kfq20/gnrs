from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from .data_loader import load_json
from .representations import AtomicGoal, ClauseGraph, add_payloads


@dataclass(frozen=True)
class TongWorldModel:
    roles: Tuple[str, ...]
    actions: Tuple[str, ...]
    observables: Tuple[str, ...]
    evidence_channels: Tuple[str, ...]
    scenes: Tuple[str, ...]
    organization_types: Tuple[str, ...]

    def supports_action(self, action: str) -> bool:
        return action in self.actions

    def supports_observable(self, observable: str) -> bool:
        return observable in self.observables

    def supports_evidence(self, evidence: str) -> bool:
        return evidence in self.evidence_channels

    def supports_role(self, role: str) -> bool:
        return role in self.roles

    def supports_scene(self, scene: str) -> bool:
        return scene in self.scenes


def build_default_world_model() -> TongWorldModel:
    raw = load_json("world_model.json")
    return TongWorldModel(
        roles=tuple(raw["roles"]),
        actions=tuple(raw["actions"]),
        observables=tuple(raw["observables"]),
        evidence_channels=tuple(raw["evidence_channels"]),
        scenes=tuple(raw["scenes"]),
        organization_types=tuple(raw["organization_types"]),
    )


def load_seed_templates() -> Dict[str, Dict[str, object]]:
    raw = load_json("seed_templates.json")
    return {key: dict(value) for key, value in raw.items()}


def build_seed_clause(goal: AtomicGoal) -> ClauseGraph:
    template = load_seed_templates()[goal.category]
    graph = ClauseGraph(
        clause_id=f"clause_{goal.goal_id}",
        title=str(template["title"]),
        value_vector=dict(template["value_vector"]),
        metadata={"origin_goal": goal.goal_id, "category": goal.category},
    )
    add_payloads(graph, "scope", list(goal.roles) + list(goal.scene_tags))
    for node_type in (
        "trigger",
        "required_action",
        "forbidden_action",
        "evidence",
        "exception",
        "enforcement",
        "appeal",
    ):
        add_payloads(graph, node_type, template[node_type])
    return graph


def build_demo_goals() -> Tuple[AtomicGoal, ...]:
    raw_goals = load_json("seed_goals.json")
    goals = []
    for item in raw_goals:
        goals.append(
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
                required_actions=tuple(item.get("required_actions", [])),
                forbidden_actions=tuple(item.get("forbidden_actions", [])),
                required_observables=tuple(item.get("required_observables", [])),
                required_evidence=tuple(item.get("required_evidence", [])),
            )
        )
    return tuple(goals)
