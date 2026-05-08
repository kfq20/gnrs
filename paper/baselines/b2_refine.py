from __future__ import annotations

import json
from typing import Any, Mapping

from paper.baselines.b2_schema import generate_schema
from paper.baselines.build_from_dict import build_aog_from_schema
from paper.baselines.prompting import load_prompt, schema_user_prompt
from paper.common import goal_full_description
from paper.nl_renderer import render_aog, render_dict
from paper.utils.llm_client import LLMClient
from tongworld_charter.representations import AtomicGoal
from tongworld_charter.world_model import TongWorldModel


def run(
    goal: AtomicGoal,
    client: LLMClient,
    *,
    world: TongWorldModel | None = None,
    projection: Mapping[str, Any] | None = None,
    model: str | None = None,
    seed: int | None = None,
) -> dict:
    initial_schema, initial_response = generate_schema(
        goal,
        client,
        model=model,
        seed=seed,
        world=world,
        projection=projection,
        grounding=False,
        method="B2-R",
    )
    initial_clause = render_dict(goal, initial_schema)
    critique, critique_response = client.complete_json(
        [
            {"role": "system", "content": "You critique charter clauses with the five-dimension GNRS rubric. Output strict JSON."},
            {
                "role": "user",
                "content": (
                    f"Management goal:\n{goal_full_description(goal)}\n\n"
                    f"Charter clause:\n{initial_clause}\n\n"
                    "Score specificity, executability, fluency, professional_readability, faithfulness as integers 1-5 "
                    "and list concrete revision suggestions."
                ),
            },
        ],
        model=model,
        seed=seed,
        role="critique",
        method="B2-R",
        goal_id=goal.goal_id,
        prompt_version="b2_refine.v1",
    )
    revised_schema, revise_response = client.complete_json(
        [
            {"role": "system", "content": load_prompt("b2_refine.v1.txt")},
            {
                "role": "user",
                "content": (
                    schema_user_prompt(goal, world=world, projection=projection, grounding=bool(world and projection))
                    + "\n\nOriginal JSON:\n"
                    + json.dumps(initial_schema, ensure_ascii=False)
                    + "\n\nCritique JSON:\n"
                    + json.dumps(critique, ensure_ascii=False)
                    + "\n\nRevise the original JSON. Output only the revised JSON."
                ),
            },
        ],
        model=model,
        seed=seed,
        role="revise",
        method="B2-R",
        goal_id=goal.goal_id,
        prompt_version="b2_refine.v1",
    )
    assembly = build_aog_from_schema(goal, revised_schema, source="b2_refine")
    return {
        "method": "B2-R",
        "goal": goal,
        "schema": revised_schema,
        "initial_schema": initial_schema,
        "critique": critique,
        "assembly": assembly,
        "nl_clause": render_aog(goal, assembly.graph),
        "llm_response": revise_response,
        "initial_response": initial_response,
        "critique_response": critique_response,
    }

