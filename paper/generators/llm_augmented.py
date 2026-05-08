from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Mapping

from paper.baselines.prompting import load_prompt
from paper.common import compact_world_summary, goal_full_description
from paper.utils.llm_client import LLMClient
from tongworld_charter.candidate_generators import CandidateBundle, SlotCandidate
from tongworld_charter.charter_aog import SelectionMode, SlotType
from tongworld_charter.representations import AtomicGoal
from tongworld_charter.world_model import TongWorldModel


SLOT_MAP = {
    "TRIGGER": SlotType.EVENT_TRIGGER,
    "NORM_BODY": SlotType.MIXED_NORM,
    "EVIDENCE_POLICY": SlotType.EVIDENCE_ATOM,
    "EXCEPTION": SlotType.EXCEPTION,
    "ENFORCEMENT": SlotType.ENFORCEMENT,
    "APPEAL": SlotType.APPEAL,
}


@dataclass(frozen=True)
class FilterStats:
    kept: int = 0
    dropped: int = 0


def _tokens(values: list[str]) -> set[str]:
    out: set[str] = set()
    for value in values:
        for token in re.split(r"[^A-Za-z0-9_]+", str(value).lower()):
            if len(token) >= 3:
                out.add(token)
        for token in str(value).lower().split("_"):
            if len(token) >= 3:
                out.add(token)
    return out


def _grounding_vocab(world: TongWorldModel, projection: Mapping[str, Any]) -> set[str]:
    values: list[str] = []
    values.extend(world.roles)
    values.extend(world.actions)
    values.extend(world.observables)
    values.extend(world.evidence_channels)
    values.extend(world.scenes)
    raw = projection["action_projection"]["raw_action_sources"]
    for key in ("child_actions", "npc_action_names", "composite_actions", "animation_atoms"):
        values.extend(raw.get(key, ()))
    values.extend(projection["evidence_projection"].keys())
    values.extend(projection["observable_projection"].keys())
    values.extend(projection["scene_projection"]["room_families"].keys())
    return _tokens(values)


def _slot_for_goal(goal: AtomicGoal, slot_name: str) -> SlotType:
    if slot_name == "NORM_BODY":
        if goal.required_actions and goal.forbidden_actions:
            return SlotType.MIXED_NORM
        if goal.forbidden_actions:
            return SlotType.PROHIBITION
        return SlotType.OBLIGATION
    return SLOT_MAP.get(slot_name, SlotType.TEXT_ATOM)


def generate(
    goal: AtomicGoal,
    world: TongWorldModel,
    projection: Mapping[str, Any],
    client: LLMClient,
    *,
    model: str | None = None,
    seed: int | None = None,
) -> tuple[CandidateBundle, FilterStats]:
    summary = compact_world_summary(world, projection, limit=80)
    prompt = {
        "goal": goal_full_description(goal),
        "world_summary": summary,
        "required_output": {
            "TRIGGER": [{"label": "string", "payloads": ["string"], "score_hint": 0.0}],
            "NORM_BODY": [{"label": "string", "payloads": ["string"], "score_hint": 0.0}],
            "EVIDENCE_POLICY": [{"label": "string", "payloads": ["string"], "score_hint": 0.0}],
            "EXCEPTION": [{"label": "string", "payloads": ["string"], "score_hint": 0.0}],
            "ENFORCEMENT": [{"label": "string", "payloads": ["string"], "score_hint": 0.0}],
            "APPEAL": [{"label": "string", "payloads": ["string"], "score_hint": 0.0}],
        },
    }
    data, _ = client.complete_json(
        [
            {"role": "system", "content": load_prompt("llm_augmented_generator.v1.txt")},
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=False, indent=2)},
        ],
        model=model,
        seed=seed,
        role="llm_augmented",
        method="LLM-AUG",
        goal_id=goal.goal_id,
        prompt_version="llm_augmented_generator.v1",
    )
    vocab = _grounding_vocab(world, projection)
    bundle = CandidateBundle(goal_id=goal.goal_id, title=f"llm_augmented::{goal.name}")
    kept = 0
    dropped = 0
    for slot_name, items in dict(data).items():
        slot_type = _slot_for_goal(goal, str(slot_name))
        if slot_type == SlotType.TEXT_ATOM:
            continue
        for item in items or []:
            payloads = tuple(str(payload) for payload in item.get("payloads", ()) if str(payload))
            if not payloads:
                dropped += 1
                continue
            if not (_tokens(list(payloads)) & vocab):
                dropped += 1
                continue
            try:
                hint = max(0.0, min(1.0, float(item.get("score_hint", 0.5))))
            except (TypeError, ValueError):
                hint = 0.5
            bundle.add(
                SlotCandidate(
                    slot_type=slot_type,
                    label=str(item.get("label", f"llm {slot_name.lower()}"))[:80],
                    payloads=payloads,
                    source="llm_augmented",
                    score_hint=hint,
                    selection_mode=SelectionMode.SET,
                )
            )
            kept += 1
            if slot_name == "EVIDENCE_POLICY" and len(payloads) >= 2:
                bundle.add(
                    SlotCandidate(
                        slot_type=SlotType.MULTI_EVIDENCE_AND,
                        label="llm evidence policy",
                        payloads=("combine LLM-proposed evidence atoms before judgment",),
                        source="llm_augmented",
                        score_hint=max(0.5, hint - 0.05),
                    )
                )
    return bundle, FilterStats(kept=kept, dropped=dropped)

