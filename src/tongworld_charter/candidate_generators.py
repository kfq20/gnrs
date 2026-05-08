from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Protocol, Sequence, Tuple

from .ai_town_adapter import load_ai_town_projection
from .charter_aog import SelectionMode, SlotType
from .representations import AtomicGoal
from .world_model import TongWorldModel, load_seed_templates


@dataclass(frozen=True)
class SlotCandidate:
    slot_type: SlotType
    label: str
    payloads: Tuple[str, ...]
    source: str
    score_hint: float = 0.0
    selection_mode: SelectionMode | None = None
    metadata: Dict[str, object] = field(default_factory=dict)


@dataclass
class CandidateBundle:
    goal_id: str
    title: str
    candidates: Dict[SlotType, List[SlotCandidate]] = field(default_factory=dict)

    def add(self, candidate: SlotCandidate) -> None:
        self.candidates.setdefault(candidate.slot_type, []).append(candidate)

    def get(self, slot_type: SlotType) -> List[SlotCandidate]:
        return self.candidates.get(slot_type, [])


class CandidateGenerator(Protocol):
    def generate(self, goal: AtomicGoal, world: TongWorldModel) -> CandidateBundle: ...


def merge_bundles(goal_id: str, title: str, bundles: Sequence[CandidateBundle]) -> CandidateBundle:
    merged = CandidateBundle(goal_id=goal_id, title=title)
    for bundle in bundles:
        for slot_type, items in bundle.candidates.items():
            merged.candidates.setdefault(slot_type, []).extend(items)
    return merged


class RuleBasedGenerator:
    def __init__(self) -> None:
        self.templates = load_seed_templates()

    def generate(self, goal: AtomicGoal, world: TongWorldModel) -> CandidateBundle:
        template = self.templates.get(goal.category, {})
        bundle = CandidateBundle(goal_id=goal.goal_id, title=f"rule_based::{goal.name}")

        bundle.add(
            SlotCandidate(
                slot_type=SlotType.ROLE_SET,
                label="role set from goal",
                payloads=goal.roles,
                source="rule_based",
                score_hint=0.95,
            )
        )
        bundle.add(
            SlotCandidate(
                slot_type=SlotType.SCENE_SET,
                label="scene set from goal",
                payloads=goal.scene_tags,
                source="rule_based",
                score_hint=0.95,
            )
        )
        if goal.objects:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.OBJECT_SET,
                    label="object set from goal",
                    payloads=goal.objects,
                    source="rule_based",
                    score_hint=0.9,
                )
            )

        for slot_type, template_key, label, mode in (
            (SlotType.EVENT_TRIGGER, "trigger", "template trigger", SelectionMode.SET),
            (SlotType.REQUIRED_ACTION, "required_action", "template required actions", SelectionMode.SET),
            (SlotType.FORBIDDEN_ACTION, "forbidden_action", "template forbidden actions", SelectionMode.SET),
            (SlotType.EVIDENCE_ATOM, "evidence", "template evidence atoms", SelectionMode.SET),
            (SlotType.EXCEPTION, "exception", "template exceptions", SelectionMode.SET),
            (SlotType.ENFORCEMENT, "enforcement", "template enforcement", SelectionMode.SET),
            (SlotType.APPEAL, "appeal", "template appeals", SelectionMode.SET),
        ):
            values = tuple(template.get(template_key, []))
            if values:
                bundle.add(
                    SlotCandidate(
                        slot_type=slot_type,
                        label=label,
                        payloads=values,
                        source="rule_based",
                        score_hint=0.85,
                        selection_mode=mode,
                    )
                )

        for parameter_name, values in template.get("parameters", {}).items():
            slot_type = _parameter_slot_type(parameter_name)
            if slot_type is None:
                continue
            bundle.add(
                SlotCandidate(
                    slot_type=slot_type,
                    label=f"parameter::{parameter_name}",
                    payloads=tuple(f"{parameter_name}={value}" for value in values),
                    source="rule_based",
                    score_hint=0.8,
                    selection_mode=SelectionMode.EXCLUSIVE,
                    metadata={"parameter_name": parameter_name, "raw_values": tuple(values)},
                )
            )

        if goal.required_actions and goal.forbidden_actions:
            norm_label = "mixed norm from goal"
            norm_payloads = goal.required_actions + goal.forbidden_actions
            slot = SlotType.MIXED_NORM
        elif goal.required_actions:
            norm_label = "obligation norm from goal"
            norm_payloads = goal.required_actions
            slot = SlotType.OBLIGATION
        elif goal.forbidden_actions:
            norm_label = "prohibition norm from goal"
            norm_payloads = goal.forbidden_actions
            slot = SlotType.PROHIBITION
        else:
            norm_label = "template mixed norm"
            norm_payloads = tuple(template.get("required_action", [])) + tuple(template.get("forbidden_action", []))
            slot = SlotType.MIXED_NORM
        if norm_payloads:
            bundle.add(
                SlotCandidate(
                    slot_type=slot,
                    label=norm_label,
                    payloads=tuple(norm_payloads),
                    source="rule_based",
                    score_hint=0.9,
                )
            )

        evidence_count = len(tuple(template.get("evidence", [])))
        if evidence_count >= 3:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.MULTI_EVIDENCE_AND,
                    label="strict evidence policy",
                    payloads=("all listed evidence atoms should jointly support judgment",),
                    source="rule_based",
                    score_hint=0.78,
                    metadata={"arity": evidence_count},
                )
            )
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.MULTI_EVIDENCE_OR,
                    label="fallback evidence policy",
                    payloads=("one of the listed evidence atoms may support preliminary judgment",),
                    source="rule_based",
                    score_hint=0.55,
                    metadata={"arity": evidence_count},
                )
            )

        return bundle


class WorldDerivedGenerator:
    def generate(self, goal: AtomicGoal, world: TongWorldModel) -> CandidateBundle:
        bundle = CandidateBundle(goal_id=goal.goal_id, title=f"world_derived::{goal.name}")

        world_roles = tuple(role for role in goal.roles if world.supports_role(role))
        if world_roles:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.ROLE_SET,
                    label="grounded roles",
                    payloads=world_roles,
                    source="world_derived",
                    score_hint=1.0,
                )
            )

        world_scenes = tuple(scene for scene in goal.scene_tags if world.supports_scene(scene))
        if world_scenes:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.SCENE_SET,
                    label="grounded scenes",
                    payloads=world_scenes,
                    source="world_derived",
                    score_hint=1.0,
                )
            )

        if goal.required_actions:
            action_payloads = tuple(action for action in goal.required_actions if world.supports_action(action))
            if action_payloads:
                bundle.add(
                    SlotCandidate(
                        slot_type=SlotType.REQUIRED_ACTION,
                        label="required actions grounded in world",
                        payloads=action_payloads,
                        source="world_derived",
                        score_hint=1.0,
                        selection_mode=SelectionMode.SET,
                    )
                )
                bundle.add(
                    SlotCandidate(
                        slot_type=SlotType.EVENT_TRIGGER,
                        label="action-linked event trigger",
                        payloads=tuple(f"rule is checked around action {action}" for action in action_payloads),
                        source="world_derived",
                        score_hint=0.72,
                    )
                )

        if goal.forbidden_actions:
            forbidden_payloads = tuple(action for action in goal.forbidden_actions if world.supports_action(action))
            if forbidden_payloads:
                bundle.add(
                    SlotCandidate(
                        slot_type=SlotType.FORBIDDEN_ACTION,
                        label="forbidden actions grounded in world",
                        payloads=forbidden_payloads,
                        source="world_derived",
                        score_hint=1.0,
                        selection_mode=SelectionMode.SET,
                    )
                )

        observable_atoms = tuple(obs for obs in goal.required_observables if world.supports_observable(obs))
        evidence_atoms = tuple(ev for ev in goal.required_evidence if world.supports_evidence(ev))
        if observable_atoms or evidence_atoms:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.EVIDENCE_ATOM,
                    label="grounded evidence atoms",
                    payloads=observable_atoms + evidence_atoms,
                    source="world_derived",
                    score_hint=1.0,
                    selection_mode=SelectionMode.SET,
                )
            )
            if len(observable_atoms) + len(evidence_atoms) >= 2:
                bundle.add(
                    SlotCandidate(
                        slot_type=SlotType.MULTI_EVIDENCE_AND,
                        label="hybrid world evidence policy",
                        payloads=("combine observables and logs for stronger judgment",),
                        source="world_derived",
                        score_hint=0.86,
                    )
                )

        if "fatigue" in world.observables or "hp" in world.observables:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.EXCEPTION,
                    label="state-based exception",
                    payloads=("severe fatigue or injury evidenced in state_log",),
                    source="world_derived",
                    score_hint=0.8,
                )
            )

        if "patrol_report" in world.evidence_channels:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.APPEAL,
                    label="patrol-review appeal",
                    payloads=("appeal can escalate to patrol review if factual dispute remains",),
                    source="world_derived",
                    score_hint=0.62,
                )
            )

        if goal.category == "attendance":
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.TIME_TRIGGER,
                    label="attendance time trigger",
                    payloads=("check within configured shift start and end windows",),
                    source="world_derived",
                    score_hint=0.88,
                )
            )
        elif goal.category == "property":
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.EVENT_TRIGGER,
                    label="property interaction trigger",
                    payloads=("trigger when a member enters owned area or acts on owned goods",),
                    source="world_derived",
                    score_hint=0.9,
                )
            )
        elif goal.category == "task_execution":
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.EVENT_TRIGGER,
                    label="contract acceptance trigger",
                    payloads=("trigger when task status changes to accepted",),
                    source="world_derived",
                    score_hint=0.9,
                )
            )

        return bundle


class AiTownDerivedGenerator:
    """Generate AOG slot candidates from AI-town implementation fields."""

    def __init__(self, projection: Mapping[str, Any] | None = None) -> None:
        self.projection = projection or load_ai_town_projection()

    def generate(self, goal: AtomicGoal, world: TongWorldModel) -> CandidateBundle:
        bundle = CandidateBundle(goal_id=goal.goal_id, title=f"ai_town_derived::{goal.name}")

        scene_payloads = self._scene_payloads(goal)
        if scene_payloads:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.SCENE_SET,
                    label="AI-town grounded scenes",
                    payloads=scene_payloads,
                    source="ai_town_derived",
                    score_hint=1.05,
                    metadata={"support": "room_info_with_location"},
                )
            )

        object_payloads = self._object_payloads(goal)
        if object_payloads:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.OBJECT_SET,
                    label="AI-town resource objects",
                    payloads=object_payloads,
                    source="ai_town_derived",
                    score_hint=1.02,
                    metadata={"support": "entity_resources_with_captions"},
                )
            )

        required_payloads = tuple(self._action_payload(action) for action in goal.required_actions)
        forbidden_payloads = tuple(self._action_payload(action) for action in goal.forbidden_actions)
        if required_payloads:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.REQUIRED_ACTION,
                    label="AI-town executable required actions",
                    payloads=required_payloads,
                    source="ai_town_derived",
                    score_hint=1.08,
                    selection_mode=SelectionMode.SET,
                )
            )
        if forbidden_payloads:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.FORBIDDEN_ACTION,
                    label="AI-town executable forbidden actions",
                    payloads=forbidden_payloads,
                    source="ai_town_derived",
                    score_hint=1.08,
                    selection_mode=SelectionMode.SET,
                )
            )

        if required_payloads and forbidden_payloads:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.MIXED_NORM,
                    label="AI-town mixed norm",
                    payloads=("AI-town obligation and prohibition are both active",),
                    source="ai_town_derived",
                    score_hint=1.09,
                    selection_mode=SelectionMode.SET,
                )
            )
        elif required_payloads:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.OBLIGATION,
                    label="AI-town obligation norm",
                    payloads=required_payloads,
                    source="ai_town_derived",
                    score_hint=1.09,
                    selection_mode=SelectionMode.SET,
                )
            )
        elif forbidden_payloads:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.PROHIBITION,
                    label="AI-town prohibition norm",
                    payloads=forbidden_payloads,
                    source="ai_town_derived",
                    score_hint=1.09,
                    selection_mode=SelectionMode.SET,
                )
            )

        trigger_payloads = self._trigger_payloads(goal, scene_payloads)
        if trigger_payloads:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.EVENT_TRIGGER,
                    label="AI-town event trigger",
                    payloads=trigger_payloads,
                    source="ai_town_derived",
                    score_hint=1.04,
                    selection_mode=SelectionMode.SET,
                )
            )

        evidence_payloads = self._evidence_payloads(goal)
        if evidence_payloads:
            bundle.add(
                SlotCandidate(
                    slot_type=SlotType.EVIDENCE_ATOM,
                    label="AI-town evidence atoms",
                    payloads=evidence_payloads,
                    source="ai_town_derived",
                    score_hint=1.08,
                    selection_mode=SelectionMode.SET,
                )
            )
            if len(evidence_payloads) >= 2:
                bundle.add(
                    SlotCandidate(
                        slot_type=SlotType.MULTI_EVIDENCE_AND,
                        label="AI-town evidence chain",
                        payloads=("combine AI-town room, movement, and object-interaction evidence before judgment",),
                        source="ai_town_derived",
                        score_hint=1.0,
                    )
                )

        bundle.add(
            SlotCandidate(
                slot_type=SlotType.EXCEPTION,
                label="AI-town need-state exception",
                payloads=("fatigue, hunger, thirst, or blocked movement can be reviewed through state_log and room_presence_log",),
                source="ai_town_derived",
                score_hint=0.92,
            )
        )
        bundle.add(
            SlotCandidate(
                slot_type=SlotType.ENFORCEMENT,
                label="AI-town restorative enforcement",
                payloads=("restore the object or room state before any stronger sanction",),
                source="ai_town_derived",
                score_hint=0.9,
            )
        )
        bundle.add(
            SlotCandidate(
                slot_type=SlotType.APPEAL,
                label="AI-town evidence review appeal",
                payloads=("review movement_log, room_presence_log, object_interaction_log, and the actor's Speak explanation",),
                source="ai_town_derived",
                score_hint=0.91,
            )
        )

        return bundle

    def _scene_payloads(self, goal: AtomicGoal) -> tuple[str, ...]:
        room_families = self.projection["scene_projection"]["room_families"]
        rooms = [
            room
            for family in room_families.values()
            for room in family["rooms"]
        ]
        payloads: list[str] = []
        for scene in goal.scene_tags:
            matched_rooms = [
                room
                for room in rooms
                if scene in {room["room_name"], room["room_category"], room["zh_name"]}
            ]
            if matched_rooms:
                payloads.extend(room["room_name"] for room in matched_rooms[:4])
            else:
                payloads.append(scene)
        return tuple(dict.fromkeys(payloads))

    def _object_payloads(self, goal: AtomicGoal) -> tuple[str, ...]:
        families = self.projection["resource_projection"]["families"]
        top_types = {
            item["type"].lower()
            for item in self.projection["resource_projection"]["top_resource_types"]
        }
        payloads: list[str] = []
        for obj in goal.objects:
            lowered = obj.lower()
            matched_family = self._matching_resource_families(lowered, families)
            if matched_family:
                payloads.append(f"{obj} backed by resource_family:{matched_family[0]}")
            elif lowered in top_types:
                payloads.append(f"{obj} backed by AI-town resource type")
            else:
                payloads.append(obj)
        return tuple(payloads)

    def _matching_resource_families(self, lowered: str, families: Mapping[str, Any]) -> list[str]:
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
        def by_priority(values: list[str]) -> list[str]:
            return sorted(values, key=lambda item: priority.get(item, 99))

        exact_family = [family for family in families if lowered == family.lower()]
        if exact_family:
            return by_priority(exact_family)
        exact_type = [
            family
            for family, item in families.items()
            if any(lowered == top["type"].lower() for top in item["top_types"])
            or any(lowered == example["type"].lower() or lowered == example["owl"].lower() for example in item["examples"])
        ]
        if exact_type:
            return by_priority(exact_type)
        semantic_family = [family for family in families if lowered in family.lower()]
        if semantic_family:
            return by_priority(semantic_family)
        return [
            family
            for family, item in families.items()
            if any(lowered in example["type"].lower().split() or lowered in example["owl"].lower().split() for example in item["examples"])
        ]

    def _action_payload(self, action: str) -> str:
        support = self.projection["action_projection"]["canonical_action_support"].get(action)
        raw = self.projection["action_projection"]["raw_action_sources"]
        raw_actions = set(raw["child_actions"]) | set(raw["npc_action_names"]) | set(raw["composite_actions"])
        if action in raw_actions:
            return f"{action} directly backed by raw AI-town action"
        if support is None:
            return f"{action} backed by AI-town primitive or raw action name"
        direct = support["direct_sources"]
        inferred = support["inferred_sources"]
        if direct:
            return f"{action} directly backed by {', '.join(direct)}"
        if inferred:
            return f"{action} inferred via {', '.join(inferred)}"
        return f"{action} missing in current AI-town action data"

    def _trigger_payloads(self, goal: AtomicGoal, scene_payloads: tuple[str, ...]) -> tuple[str, ...]:
        payloads: list[str] = []
        if scene_payloads:
            payloads.append(f"MoveTo event: actor enters or acts inside AI-town scene {', '.join(scene_payloads[:3])}")
        if goal.required_actions:
            payloads.append("rule is checked when AI-town action sequence starts: " + " -> ".join(goal.required_actions))
        if goal.forbidden_actions:
            payloads.append("rule is checked before forbidden AI-town action: " + " / ".join(goal.forbidden_actions))
        return tuple(payloads)

    def _evidence_payloads(self, goal: AtomicGoal) -> tuple[str, ...]:
        evidence_projection = self.projection["evidence_projection"]
        observable_projection = self.projection["observable_projection"]
        payloads: list[str] = []
        for evidence in goal.required_evidence:
            if evidence in evidence_projection and evidence_projection[evidence]["status"] != "missing":
                payloads.append(evidence)
        for observable in goal.required_observables:
            if observable in observable_projection and observable_projection[observable]["status"] != "missing":
                payloads.append(observable)
        return tuple(dict.fromkeys(payloads))


def generate_candidates(
    goal: AtomicGoal,
    world: TongWorldModel,
    *,
    include_ai_town: bool = False,
    ai_town_projection: Mapping[str, Any] | None = None,
) -> CandidateBundle:
    generators = [RuleBasedGenerator(), WorldDerivedGenerator()]
    if include_ai_town:
        generators.append(AiTownDerivedGenerator(ai_town_projection))
    bundles = [generator.generate(goal, world) for generator in generators]
    return merge_bundles(goal.goal_id, goal.name, bundles)


def _parameter_slot_type(parameter_name: str) -> SlotType | None:
    if any(key in parameter_name for key in ("trigger", "deadline")):
        return SlotType.TRIGGER_PARAMETER
    if "appeal" in parameter_name:
        return SlotType.APPEAL_PARAMETER
    if any(key in parameter_name for key in ("repeat", "sanction", "violation")):
        return SlotType.ENFORCEMENT_PARAMETER
    return SlotType.PARAMETER
