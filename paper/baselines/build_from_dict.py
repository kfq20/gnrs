from __future__ import annotations

from typing import Any, Mapping

from tongworld_charter.aog_assembly import AOGAssembler, AssemblyResult
from tongworld_charter.candidate_generators import CandidateBundle, SlotCandidate
from tongworld_charter.charter_aog import SelectionMode, SlotType
from tongworld_charter.representations import AtomicGoal


def _strings(values: Any) -> tuple[str, ...]:
    if values is None:
        return ()
    if isinstance(values, str):
        return (values,)
    if isinstance(values, Mapping):
        return tuple(f"{key}={value}" for key, value in values.items())
    return tuple(str(value) for value in values if str(value))


def bundle_from_schema(goal: AtomicGoal, data: Mapping[str, Any], source: str = "llm_schema") -> CandidateBundle:
    bundle = CandidateBundle(goal_id=goal.goal_id, title=f"{source}::{goal.name}")
    scope = dict(data.get("scope", {}) or {})
    trigger = dict(data.get("trigger", {}) or {})
    norm = dict(data.get("norm_body", {}) or {})
    evidence = dict(data.get("evidence_policy", {}) or {})
    procedure = dict(data.get("procedure", {}) or {})

    for slot, key, fallback in (
        (SlotType.ROLE_SET, "roles", goal.roles),
        (SlotType.SCENE_SET, "scenes", goal.scene_tags),
        (SlotType.OBJECT_SET, "objects", goal.objects),
    ):
        payloads = _strings(scope.get(key)) or tuple(fallback)
        if payloads:
            bundle.add(SlotCandidate(slot, f"{source} {key}", payloads, source, 0.75, SelectionMode.SET))

    kind = str(trigger.get("kind", "event")).lower()
    trigger_slot = {
        "time": SlotType.TIME_TRIGGER,
        "state": SlotType.STATE_TRIGGER,
    }.get(kind, SlotType.EVENT_TRIGGER)
    trigger_payloads = _strings(trigger.get("description")) or ("the rule condition occurs",)
    bundle.add(SlotCandidate(trigger_slot, f"{source} trigger", trigger_payloads, source, 0.72))
    params = _strings(trigger.get("parameters"))
    if params:
        bundle.add(SlotCandidate(SlotType.TRIGGER_PARAMETER, f"{source} trigger parameters", params, source, 0.65))

    required = _strings(norm.get("required_actions")) or tuple(goal.required_actions)
    forbidden = _strings(norm.get("forbidden_actions")) or tuple(goal.forbidden_actions)
    kind = str(norm.get("kind", "")).lower()
    if required and forbidden or kind == "mixed":
        bundle.add(SlotCandidate(SlotType.MIXED_NORM, f"{source} mixed norm", required + forbidden, source, 0.74))
    elif forbidden or kind == "prohibition":
        bundle.add(SlotCandidate(SlotType.PROHIBITION, f"{source} prohibition", forbidden, source, 0.74))
    elif required:
        bundle.add(SlotCandidate(SlotType.OBLIGATION, f"{source} obligation", required, source, 0.74))
    if required:
        bundle.add(SlotCandidate(SlotType.REQUIRED_ACTION, f"{source} required actions", required, source, 0.76, SelectionMode.SET))
    if forbidden:
        bundle.add(SlotCandidate(SlotType.FORBIDDEN_ACTION, f"{source} forbidden actions", forbidden, source, 0.76, SelectionMode.SET))

    atoms = _strings(evidence.get("atoms")) or tuple(goal.required_evidence)
    if atoms:
        bundle.add(SlotCandidate(SlotType.EVIDENCE_ATOM, f"{source} evidence atoms", atoms, source, 0.76, SelectionMode.SET))
        policy = str(evidence.get("policy", "AND")).upper()
        policy_slot = SlotType.MULTI_EVIDENCE_OR if policy == "OR" else SlotType.MULTI_EVIDENCE_AND
        bundle.add(SlotCandidate(policy_slot, f"{source} evidence policy {policy}", (f"{policy} evidence policy",), source, 0.70))

    for slot, key in (
        (SlotType.EXCEPTION, "exceptions"),
        (SlotType.ENFORCEMENT, "enforcement"),
        (SlotType.APPEAL, "appeals"),
    ):
        payloads = _strings(procedure.get(key))
        if payloads:
            bundle.add(SlotCandidate(slot, f"{source} {key}", payloads, source, 0.72, SelectionMode.SET))
    proc_params = _strings(procedure.get("parameters"))
    if proc_params:
        bundle.add(SlotCandidate(SlotType.ENFORCEMENT_PARAMETER, f"{source} procedure parameters", proc_params, source, 0.60))

    return bundle


def build_aog_from_schema(goal: AtomicGoal, data: Mapping[str, Any], source: str = "llm_schema") -> AssemblyResult:
    bundle = bundle_from_schema(goal, data, source=source)
    preferred = {slot: max(items, key=lambda item: item.score_hint) for slot, items in bundle.candidates.items()}
    return AOGAssembler().assemble(goal, bundle, preferred=preferred)

