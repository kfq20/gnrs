from __future__ import annotations

from typing import Any, Mapping

from paper.baselines.b2_schema import run as run_b2
from paper.utils.llm_client import LLMClient
from tongworld_charter.representations import AtomicGoal
from tongworld_charter.world_model import TongWorldModel


def run(
    goal: AtomicGoal,
    client: LLMClient,
    *,
    world: TongWorldModel,
    projection: Mapping[str, Any],
    model: str | None = None,
    seed: int | None = None,
) -> dict:
    return run_b2(
        goal,
        client,
        model=model,
        seed=seed,
        world=world,
        projection=projection,
        grounding=True,
        method="B2-G",
    )

