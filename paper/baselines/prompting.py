from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from paper.common import PAPER_DIR, compact_world_summary, goal_full_description
from tongworld_charter.representations import AtomicGoal
from tongworld_charter.world_model import TongWorldModel


def load_prompt(name: str) -> str:
    return (PAPER_DIR / "prompts" / name).read_text(encoding="utf-8").strip()


def schema_user_prompt(
    goal: AtomicGoal,
    *,
    world: TongWorldModel | None = None,
    projection: Mapping[str, Any] | None = None,
    grounding: bool = False,
) -> str:
    body = f"""
Management goal:
{goal_full_description(goal)}

Produce JSON with this exact schema:
{{
  "scope": {{"roles": [string], "scenes": [string], "objects": [string]}},
  "trigger": {{"kind": "event"|"time"|"state", "description": string, "parameters": {{string: string}}}},
  "norm_body": {{"kind": "obligation"|"prohibition"|"mixed", "required_actions": [string], "forbidden_actions": [string]}},
  "evidence_policy": {{"atoms": [string], "policy": "AND"|"OR"|"single"}},
  "procedure": {{"exceptions": [string], "enforcement": [string], "appeals": [string], "parameters": {{string: string}}}}
}}

Use available goal roles, scenes, actions, and evidence verbatim when possible.
"""
    if grounding and world is not None and projection is not None:
        body += "\nWorld and AI-town grounding summary:\n"
        body += json.dumps(compact_world_summary(world, projection, limit=60), ensure_ascii=False, indent=2)
        body += "\nUse only grounded entities from the summary or from the goal."
    return body.strip()

