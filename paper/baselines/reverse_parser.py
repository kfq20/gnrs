from __future__ import annotations

from paper.baselines.build_from_dict import build_aog_from_schema
from paper.baselines.prompting import load_prompt, schema_user_prompt
from paper.utils.llm_client import LLMClient
from tongworld_charter.aog_assembly import AssemblyResult
from tongworld_charter.representations import AtomicGoal


def reverse_parse(goal: AtomicGoal, clause: str, client: LLMClient, *, model: str | None = None, seed: int | None = None) -> tuple[dict, AssemblyResult]:
    messages = [
        {"role": "system", "content": load_prompt("reverse_parser.v1.txt")},
        {
            "role": "user",
            "content": schema_user_prompt(goal) + "\n\nCharter clause:\n" + clause,
        },
    ]
    data, _ = client.complete_json(
        messages,
        model=model,
        seed=seed,
        role="reverse_parser",
        method="B1",
        goal_id=goal.goal_id,
        prompt_version="reverse_parser.v1",
    )
    return data, build_aog_from_schema(goal, data, source="reverse_parser")

