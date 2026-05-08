from __future__ import annotations

from typing import Any, Mapping

from paper.baselines.build_from_dict import build_aog_from_schema
from paper.baselines.prompting import load_prompt, schema_user_prompt
from paper.nl_renderer import render_aog, render_dict
from paper.utils.llm_client import LLMClient
from tongworld_charter.representations import AtomicGoal
from tongworld_charter.world_model import TongWorldModel


def generate_schema(
    goal: AtomicGoal,
    client: LLMClient,
    *,
    model: str | None = None,
    seed: int | None = None,
    world: TongWorldModel | None = None,
    projection: Mapping[str, Any] | None = None,
    grounding: bool = False,
    temperature: float = 0.3,
    method: str = "B2",
) -> tuple[dict, Any]:
    prompt_name = "b2_grounding.v1.txt" if grounding else "b2_schema.v1.txt"
    data, response = client.complete_json(
        [
            {"role": "system", "content": load_prompt(prompt_name)},
            {"role": "user", "content": schema_user_prompt(goal, world=world, projection=projection, grounding=grounding)},
        ],
        model=model,
        seed=seed,
        temperature=temperature,
        role="generator",
        method=method,
        goal_id=goal.goal_id,
        prompt_version=prompt_name.removesuffix(".txt"),
    )
    return data, response


def run(
    goal: AtomicGoal,
    client: LLMClient,
    *,
    model: str | None = None,
    seed: int | None = None,
    world: TongWorldModel | None = None,
    projection: Mapping[str, Any] | None = None,
    grounding: bool = False,
    method: str = "B2",
) -> dict:
    schema, response = generate_schema(
        goal,
        client,
        model=model,
        seed=seed,
        world=world,
        projection=projection,
        grounding=grounding,
        method=method,
    )
    assembly = build_aog_from_schema(goal, schema, source=method.lower())
    return {
        "method": method,
        "goal": goal,
        "schema": schema,
        "assembly": assembly,
        "nl_clause": render_aog(goal, assembly.graph) if assembly else render_dict(goal, schema),
        "llm_response": response,
    }

