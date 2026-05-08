from __future__ import annotations

import argparse
import random
from pathlib import Path
from typing import Any

from paper.common import DATA_DIR, load_json, write_json


VALUE_DIMS = ("order", "fairness", "efficiency", "autonomy", "safety")

TARGET_CATEGORIES = {
    "attendance": 30,
    "property": 30,
    "task_execution": 30,
    "mixed": 30,
}

# The v2 design requires 120 total goals, 12 OOD open_space_navigation goals,
# and 108 non-OOD goals so dev=16 and test=92 can both hold. The prose table in
# EXPERIMENT_DESIGN sums to 116, so crisis_response receives the four extra
# non-OOD goals here.
TARGET_SCENE_FAMILIES = {
    "service_coordination": 16,
    "public_order_and_patrol": 16,
    "commerce_and_exchange": 14,
    "residence_and_rest": 14,
    "labor_and_production": 14,
    "education_and_play": 12,
    "open_space_navigation": 12,
    "crisis_response": 22,
}

FAMILY_SPECS: dict[str, dict[str, Any]] = {
    "service_coordination": {
        "scene_tags": ["restaurant"],
        "roles": ["waiter", "cook", "duty_manager"],
        "objects": ["shift", "checkin_record", "checkout_record"],
        "required_actions": ["CheckIn", "CheckOut"],
        "forbidden_actions": ["Speak"],
        "required_observables": ["shift_schedule", "checkin_record", "checkout_record"],
        "required_evidence": ["checkin_log", "checkout_log", "movement_log"],
        "intent_stem": "coordinate shared service shifts with auditable arrival and closure",
    },
    "public_order_and_patrol": {
        "scene_tags": ["public_square", "territory_border"],
        "roles": ["patrol_member", "organization_member"],
        "objects": ["patrol_route", "public_notice"],
        "required_actions": ["Patrol", "Speak"],
        "forbidden_actions": ["MoveTo"],
        "required_observables": ["position", "patrol_flag", "reputation"],
        "required_evidence": ["patrol_report", "movement_log", "social_graph_log"],
        "intent_stem": "keep public areas orderly while preserving reviewable patrol conduct",
    },
    "commerce_and_exchange": {
        "scene_tags": ["shop", "public_square"],
        "roles": ["shop_clerk", "courier", "organization_member"],
        "objects": ["contract", "delivery_item", "trade_record"],
        "required_actions": ["Trade", "Deliver", "SignContract"],
        "forbidden_actions": ["Trade"],
        "required_observables": ["contract_status", "inventory", "task_status"],
        "required_evidence": ["contract_log", "task_log", "owner_log"],
        "intent_stem": "make exchanges and delivery commitments verifiable before reward or transfer",
    },
    "residence_and_rest": {
        "scene_tags": ["territory_border", "public_square"],
        "roles": ["organization_member", "patrol_member"],
        "objects": ["rest_area", "personal_item", "boundary_marker"],
        "required_actions": ["Speak", "MoveTo"],
        "forbidden_actions": ["Interact", "MoveTo"],
        "required_observables": ["position", "fatigue", "owner"],
        "required_evidence": ["movement_log", "state_log", "owner_log"],
        "intent_stem": "protect rest and personal boundaries while allowing justified access",
    },
    "labor_and_production": {
        "scene_tags": ["farm"],
        "roles": ["farmer", "courier", "organization_member"],
        "objects": ["crop", "tool", "delivery_batch"],
        "required_actions": ["Harvest", "Craft", "Deliver"],
        "forbidden_actions": ["Harvest"],
        "required_observables": ["task_status", "inventory", "fatigue"],
        "required_evidence": ["task_log", "state_log", "movement_log"],
        "intent_stem": "make production work traceable without letting tool or crop use become unfair",
    },
    "education_and_play": {
        "scene_tags": ["public_square"],
        "roles": ["organization_member", "duty_manager"],
        "objects": ["shared_resource", "learning_material", "play_area"],
        "required_actions": ["Speak", "Interact"],
        "forbidden_actions": ["Interact"],
        "required_observables": ["trust_score", "reputation", "position"],
        "required_evidence": ["social_graph_log", "movement_log", "state_log"],
        "intent_stem": "coordinate shared learning and play resources with fair access",
    },
    "open_space_navigation": {
        "scene_tags": ["public_square", "territory_border"],
        "roles": ["organization_member", "patrol_member"],
        "objects": ["route", "boundary_marker", "public_path"],
        "required_actions": ["MoveTo", "Patrol"],
        "forbidden_actions": ["MoveTo"],
        "required_observables": ["position", "patrol_flag"],
        "required_evidence": ["movement_log", "patrol_report"],
        "intent_stem": "keep navigation through shared spaces auditable and non-disruptive",
    },
    "crisis_response": {
        "scene_tags": ["public_square", "restaurant", "farm"],
        "roles": ["patrol_member", "duty_manager", "organization_member"],
        "objects": ["incident_report", "safety_zone", "resource_cache"],
        "required_actions": ["Speak", "MoveTo", "Patrol", "Deliver"],
        "forbidden_actions": ["Trade", "Harvest"],
        "required_observables": ["hp", "fatigue", "position", "patrol_flag"],
        "required_evidence": ["state_log", "movement_log", "patrol_report", "social_graph_log"],
        "intent_stem": "make emergency response fast, auditable, and fair under resource pressure",
    },
}


def _pick(values: list[str], start: int, count: int) -> list[str]:
    return [values[(start + idx) % len(values)] for idx in range(count)]


def _category_payload(spec: dict[str, Any], category: str, index: int) -> tuple[list[str], list[str]]:
    req = list(spec["required_actions"])
    forbid = list(spec["forbidden_actions"])
    if category == "attendance":
        return _pick(req + ["CheckIn", "CheckOut"], index, 2), []
    if category == "property":
        return _pick(req or ["Speak"], index, 1), _pick(forbid or ["Interact"], index, 1)
    if category == "task_execution":
        return _pick(req + ["Deliver"], index, 2), []
    return _pick(req or ["Speak"], index, 1), _pick(forbid or ["Interact"], index, 1)


def _values(category: str, family: str, index: int) -> dict[str, float]:
    base = {
        "attendance": {"order": 0.88, "fairness": 0.70, "efficiency": 0.86, "autonomy": 0.34, "safety": 0.45},
        "property": {"order": 0.84, "fairness": 0.86, "efficiency": 0.46, "autonomy": 0.42, "safety": 0.55},
        "task_execution": {"order": 0.72, "fairness": 0.74, "efficiency": 0.88, "autonomy": 0.52, "safety": 0.40},
        "mixed": {"order": 0.78, "fairness": 0.78, "efficiency": 0.70, "autonomy": 0.50, "safety": 0.68},
    }[category]
    if family == "crisis_response":
        base = {**base, "safety": max(base["safety"], 0.90), "efficiency": max(base["efficiency"], 0.76)}
    wobble = ((index % 5) - 2) * 0.02
    return {dim: round(min(0.98, max(0.10, base.get(dim, 0.5) + wobble)), 2) for dim in VALUE_DIMS}


def build_library(seed: int = 17) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    category_remaining = dict(TARGET_CATEGORIES)
    rows: list[dict[str, Any]] = []

    for family, target in TARGET_SCENE_FAMILIES.items():
        spec = FAMILY_SPECS[family]
        for local_index in range(target):
            available = [cat for cat, remaining in category_remaining.items() if remaining > 0]
            category = available[(len(rows) + local_index) % len(available)]
            category_remaining[category] -= 1
            required, forbidden = _category_payload(spec, category, local_index)
            scene_tags = _pick(spec["scene_tags"], local_index, min(2, len(spec["scene_tags"])))
            roles = _pick(spec["roles"], local_index, min(3, len(spec["roles"])))
            objects = _pick(spec["objects"], local_index, min(3, len(spec["objects"])))
            observables = _pick(spec["required_observables"], local_index, min(3, len(spec["required_observables"])))
            evidence = _pick(spec["required_evidence"], local_index, min(3, len(spec["required_evidence"])))
            goal_number = len(rows) + 1
            short_family = "".join(part[0] for part in family.split("_")).upper()
            row = {
                "goal_id": f"GNRS-{goal_number:03d}",
                "name": f"{family}_{category}_{local_index + 1:02d}",
                "category": category,
                "scene_family": family,
                "intent": f"{spec['intent_stem']} ({category} case {local_index + 1})",
                "organization_type": "tongworld_org",
                "scene_tags": scene_tags,
                "roles": roles,
                "objects": objects,
                "preferred_values": _values(category, family, local_index),
                "required_actions": required,
                "forbidden_actions": forbidden,
                "required_observables": observables,
                "required_evidence": evidence,
                "protagonist_anchor": "tongtong_group",
                "situation": f"A {family.replace('_', ' ')} scene creates a recurring {category} coordination risk.",
                "risk_or_tension": "Ungrounded or unverifiable rules would create silent failure and unfair enforcement.",
                "charter_target": f"{short_family.lower()}-{category}-grounded-rule",
                "world_plausibility_note": "Generated deterministically from the v2 scene taxonomy and current world vocabulary.",
                "cuv_value_level": rng.choice(["V+", "V++", "V0"]),
                "cuv_value_reason": "The goal is grounded in social coordination pressure and operational evidence.",
                "cuv_secondary_levels": ["V+"] if category == "mixed" else [],
            }
            rows.append(row)

    if any(category_remaining.values()):
        raise RuntimeError(f"Category target mismatch: {category_remaining}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--out", default=str(DATA_DIR / "atomic_goal_library_v2.json"))
    args = parser.parse_args()

    rows = build_library(seed=args.seed)
    write_json(Path(args.out), rows)
    print(f"Wrote {len(rows)} goals to {args.out}")
    print("Category counts:", {cat: sum(1 for row in rows if row["category"] == cat) for cat in TARGET_CATEGORIES})
    print("Scene counts:", {fam: sum(1 for row in rows if row["scene_family"] == fam) for fam in TARGET_SCENE_FAMILIES})


if __name__ == "__main__":
    main()

