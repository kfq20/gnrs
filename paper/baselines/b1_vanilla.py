from __future__ import annotations

from paper.baselines.prompting import load_prompt
from paper.baselines.reverse_parser import reverse_parse
from paper.common import goal_full_description
from paper.utils.llm_client import LLMClient
from tongworld_charter.representations import AtomicGoal


def run(goal: AtomicGoal, client: LLMClient, *, model: str | None = None, seed: int | None = None) -> dict:
    response = client.complete(
        [
            {"role": "system", "content": load_prompt("b1_vanilla.v1.txt")},
            {"role": "user", "content": "Management goal:\n" + goal_full_description(goal)},
        ],
        model=model,
        seed=seed,
        role="generator",
        method="B1",
        goal_id=goal.goal_id,
        prompt_version="b1_vanilla.v1",
    )
    try:
        parsed, assembly = reverse_parse(goal, response.content, client, model=model, seed=seed)
        parse_error = ""
    except Exception as exc:
        parsed = {}
        assembly = None
        parse_error = str(exc)
    return {
        "method": "B1",
        "goal": goal,
        "schema": parsed,
        "assembly": assembly,
        "nl_clause": response.content,
        "reverse_parse_error": parse_error,
        "llm_response": response,
    }

