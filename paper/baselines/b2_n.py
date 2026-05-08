from __future__ import annotations

from typing import Any, Mapping

from paper.baselines.b2_schema import generate_schema
from paper.baselines.build_from_dict import build_aog_from_schema
from paper.nl_renderer import render_aog
from paper.utils.llm_client import LLMClient
from tongworld_charter.aog_scoring import score_aog_with_ai_town
from tongworld_charter.representations import AtomicGoal
from tongworld_charter.world_model import TongWorldModel


def run(
    goal: AtomicGoal,
    client: LLMClient,
    *,
    world: TongWorldModel,
    projection: Mapping[str, Any],
    n: int = 8,
    model: str | None = None,
    seed: int | None = None,
) -> dict:
    scored = []
    for idx in range(n):
        schema, response = generate_schema(
            goal,
            client,
            model=model,
            seed=(seed or 0) * 100 + idx,
            world=world,
            projection=projection,
            grounding=False,
            temperature=0.5,
            method="B2-N",
        )
        assembly = build_aog_from_schema(goal, schema, source="b2_n")
        score = score_aog_with_ai_town(goal, assembly.graph, world, projection)
        scored.append((score.total, score.base.goal_alignment, schema, assembly, response))
    _, _, schema, assembly, response = max(scored, key=lambda item: (item[0], item[1]))
    return {
        "method": "B2-N",
        "goal": goal,
        "schema": schema,
        "assembly": assembly,
        "nl_clause": render_aog(goal, assembly.graph),
        "llm_response": response,
        "n": n,
    }

