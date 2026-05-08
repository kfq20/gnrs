from __future__ import annotations

from typing import Iterable

from paper.common import payloads_by_slot
from tongworld_charter.charter_aog import CharterAOG
from tongworld_charter.representations import AtomicGoal


def _join(items: Iterable[str], empty: str = "the relevant records") -> str:
    values = [str(item) for item in items if str(item)]
    if not values:
        return empty
    if len(values) == 1:
        return values[0]
    return ", ".join(values[:-1]) + ", and " + values[-1]


def render_aog(goal: AtomicGoal, graph: CharterAOG) -> str:
    slots = payloads_by_slot(graph)
    roles = _join(slots.get("role_set", goal.roles), "covered members")
    scenes = _join(slots.get("scene_set", goal.scene_tags), "covered scenes")
    objects = _join(slots.get("object_set", goal.objects), "covered objects")
    triggers = _join(
        slots.get("event_trigger", []) + slots.get("time_trigger", []) + slots.get("state_trigger", []),
        "the relevant condition occurs",
    )
    required = _join(slots.get("required_action", []) + slots.get("obligation", []), "")
    forbidden = _join(slots.get("forbidden_action", []) + slots.get("prohibition", []), "")
    evidence = _join(slots.get("evidence_atom", []), "available audit logs")
    exceptions = _join(slots.get("exception", []), "documented emergencies or approved reassignment")
    enforcement = _join(slots.get("enforcement", []), "proportionate corrective action")
    appeals = _join(slots.get("appeal", []), "timely review by the responsible manager")

    obligations: list[str] = []
    if required:
        obligations.append(f"must complete {required}")
    if forbidden:
        obligations.append(f"must not perform {forbidden}")
    obligation_text = " and ".join(obligations) if obligations else "must satisfy the stated operational duty"

    params = []
    for key, value in sorted(graph.parameters.items()):
        params.append(f"{key}={value}")
    param_text = f" Parameter settings are {_join(params)}." if params else ""

    return (
        f"Clause {goal.goal_id}: {goal.name}. This rule applies to {roles} in {scenes}"
        f" when they handle {objects}. It activates when {triggers}. Covered members {obligation_text}."
        f" Compliance must be evaluated with {evidence}; unsupported accusations are not sufficient."
        f" Exceptions are limited to {exceptions}. Confirmed violations receive {enforcement}."
        f" Affected members may appeal through {appeals}.{param_text}"
    )


def render_dict(goal: AtomicGoal, data: dict) -> str:
    scope = data.get("scope", {})
    trigger = data.get("trigger", {})
    norm = data.get("norm_body", {})
    evidence = data.get("evidence_policy", {})
    procedure = data.get("procedure", {})
    roles = _join(scope.get("roles", goal.roles), "covered members")
    scenes = _join(scope.get("scenes", goal.scene_tags), "covered scenes")
    trigger_text = trigger.get("description") or trigger.get("kind") or "the relevant condition occurs"
    req = _join(norm.get("required_actions", ()), "")
    forbid = _join(norm.get("forbidden_actions", ()), "")
    atoms = _join(evidence.get("atoms", goal.required_evidence), "available audit logs")
    exceptions = _join(procedure.get("exceptions", ()), "documented emergencies")
    enforcement = _join(procedure.get("enforcement", ()), "proportionate corrective action")
    appeals = _join(procedure.get("appeals", ()), "timely review")

    obligations = []
    if req:
        obligations.append(f"must complete {req}")
    if forbid:
        obligations.append(f"must not perform {forbid}")
    obligation_text = " and ".join(obligations) if obligations else "must satisfy the stated duty"
    return (
        f"Clause {goal.goal_id}: {goal.name}. This rule applies to {roles} in {scenes}. "
        f"It activates when {trigger_text}. Covered members {obligation_text}. "
        f"Verification uses {atoms}. Exceptions are {exceptions}. "
        f"Enforcement is {enforcement}. Appeals use {appeals}."
    )

