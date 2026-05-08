from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from typing import Any, Mapping

from paper.common import aog_to_dict, load_config, load_goals, load_world_and_projection, to_plain_data, write_json
from paper.generators import llm_augmented
from paper.nl_renderer import render_aog
from paper.utils.cost_tracker import CostTracker
from paper.utils.llm_client import LLMClient
from tongworld_charter.aog_assembly import AOGAssembler, AssemblyResult
from tongworld_charter.aog_scoring import AiTownAOGScoreBreakdown, AOGScoreBreakdown, score_aog, score_aog_with_ai_town
from tongworld_charter.aog_search import AOGSearch, AOGSearchResult, AOGSearchTrace, OperatorType
from tongworld_charter.candidate_generators import (
    AiTownDerivedGenerator,
    CandidateBundle,
    RuleBasedGenerator,
    SlotCandidate,
    WorldDerivedGenerator,
    merge_bundles,
)
from tongworld_charter.charter_aog import SlotType
from tongworld_charter.representations import AtomicGoal
from tongworld_charter.world_model import TongWorldModel


@dataclass
class SearchOptions:
    steps: int = 200
    temperature: float = 0.08
    include_ai_town: bool = True
    use_ai_town_score: bool = True
    with_llm: bool = True
    greedy: bool = False
    random_candidates: bool = False
    uniform_no_coord: bool = False
    no_hard_penalty: bool = False
    and_only: bool = False


class PaperAOGSearch(AOGSearch):
    def __init__(self, *args: Any, uniform_no_coord: bool = False, no_hard_penalty: bool = False, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.uniform_no_coord = uniform_no_coord
        self.no_hard_penalty = no_hard_penalty

    def _family_weights(self, breakdown: AOGScoreBreakdown | AiTownAOGScoreBreakdown):
        if self.uniform_no_coord:
            return {family: 1.0 for family in super()._family_weights(breakdown)}
        return super()._family_weights(breakdown)

    def _score(self, goal: AtomicGoal, assembly: AssemblyResult) -> AOGScoreBreakdown | AiTownAOGScoreBreakdown:
        score = super()._score(goal, assembly)
        if not self.no_hard_penalty:
            return score
        if isinstance(score, AiTownAOGScoreBreakdown):
            total = min(1.0, score.total + (0.20 if not score.base.hard_constraints_ok else 0.0))
            return AiTownAOGScoreBreakdown(
                total=total,
                base=score.base,
                real_data_grounding=score.real_data_grounding,
                direct_support=score.direct_support,
                inferred_support=score.inferred_support,
                missing_support=score.missing_support,
                support_notes=score.support_notes,
                hard_constraints_ok=score.hard_constraints_ok,
                violations=score.violations,
            )
        total = min(1.0, score.total + (0.20 if not score.hard_constraints_ok else 0.0))
        return AOGScoreBreakdown(
            total=total,
            goal_alignment=score.goal_alignment,
            world_grounding=score.world_grounding,
            executability=score.executability,
            procedural=score.procedural,
            value_alignment=score.value_alignment,
            compatibility=score.compatibility,
            hard_constraints_ok=score.hard_constraints_ok,
            violations=score.violations,
        )

    def _propose(self, preferred, bundle, breakdown):
        if not self.uniform_no_coord:
            return super()._propose(preferred, bundle, breakdown)
        operators = [
            lambda: self._parameter_only_move(preferred, bundle),
            lambda: self._evidence_policy_swap(preferred, bundle),
            lambda: self._replace_slot_candidate(preferred, bundle, breakdown),
        ]
        self.random.shuffle(operators)
        for operator in operators:
            result = operator()
            if result is not None:
                return result
        return self._replace_slot_candidate(preferred, bundle, breakdown)

    def run_with_bundle(
        self,
        goal: AtomicGoal,
        bundle: CandidateBundle,
        *,
        steps: int,
        temperature: float,
        random_candidates: bool = False,
    ) -> AOGSearchResult:
        preferred: dict[SlotType, SlotCandidate] = {}
        for slot_type, items in bundle.candidates.items():
            preferred[slot_type] = self.random.choice(items) if random_candidates else max(items, key=lambda item: item.score_hint)

        current = self.assembler.assemble(goal, bundle, preferred=preferred)
        current_score = self._score(goal, current)
        best = current
        best_score = current_score
        trace = [
            AOGSearchTrace(0, "seed", "seed", "seed", "initial", current_score.total, True),
        ]
        for step in range(1, steps + 1):
            operator_type, family, slot, chosen, proposal_pref = self._propose(preferred, bundle, current_score)
            proposal = self.assembler.assemble(goal, bundle, preferred=proposal_pref)
            proposal_score = self._score(goal, proposal)
            delta = proposal_score.total - current_score.total
            accepted = delta >= 0 or self.random.random() < math.exp(delta / max(temperature, 1e-6))
            if accepted:
                preferred = proposal_pref
                current = proposal
                current_score = proposal_score
                if proposal_score.total > best_score.total:
                    best = proposal
                    best_score = proposal_score
            trace.append(AOGSearchTrace(step, family.value, operator_type.value, slot.value, chosen.label, proposal_score.total, accepted))
        return AOGSearchResult(best_assembly=best, best_breakdown=best_score, trace=trace, bundle=bundle)


def build_bundle(
    goal: AtomicGoal,
    world: TongWorldModel,
    projection: Mapping[str, Any],
    client: LLMClient | None,
    *,
    include_ai_town: bool,
    with_llm: bool,
    and_only: bool = False,
    model: str | None = None,
    seed: int | None = None,
) -> tuple[CandidateBundle, dict[str, int]]:
    generators = [RuleBasedGenerator(), WorldDerivedGenerator()]
    if include_ai_town:
        generators.append(AiTownDerivedGenerator(projection))
    bundles = [generator.generate(goal, world) for generator in generators]
    filter_stats = {"llm_candidates_kept": 0, "llm_candidates_dropped": 0}
    if with_llm:
        if client is None:
            raise ValueError("with_llm=True requires an LLMClient")
        llm_bundle, stats = llm_augmented.generate(goal, world, projection, client, model=model, seed=seed)
        bundles.append(llm_bundle)
        filter_stats = {"llm_candidates_kept": stats.kept, "llm_candidates_dropped": stats.dropped}
    bundle = merge_bundles(goal.goal_id, goal.name, bundles)
    if and_only:
        bundle.candidates.pop(SlotType.MULTI_EVIDENCE_OR, None)
    return bundle, filter_stats


def run_method(
    method: str,
    goal: AtomicGoal,
    world: TongWorldModel,
    projection: Mapping[str, Any],
    *,
    seed: int,
    client: LLMClient | None = None,
    model: str | None = None,
    options: SearchOptions | None = None,
) -> dict:
    opts = options or SearchOptions()
    if method == "B3":
        opts = SearchOptions(**{**opts.__dict__, "include_ai_town": False, "use_ai_town_score": False, "with_llm": True})
    elif method == "B4":
        opts = SearchOptions(**{**opts.__dict__, "include_ai_town": True, "use_ai_town_score": True, "with_llm": True, "greedy": True})
    elif method == "B5":
        opts = SearchOptions(**{**opts.__dict__, "include_ai_town": True, "use_ai_town_score": True, "with_llm": False})
    elif method == "M":
        opts = SearchOptions(**{**opts.__dict__, "include_ai_town": True, "use_ai_town_score": True, "with_llm": True})
    else:
        raise ValueError(f"Unsupported search method: {method}")

    bundle, filter_stats = build_bundle(
        goal,
        world,
        projection,
        client,
        include_ai_town=opts.include_ai_town,
        with_llm=opts.with_llm,
        and_only=opts.and_only,
        model=model,
        seed=seed,
    )
    if opts.greedy:
        preferred = {slot: max(items, key=lambda item: item.score_hint) for slot, items in bundle.candidates.items()}
        assembly = AOGAssembler().assemble(goal, bundle, preferred=preferred)
        score = score_aog_with_ai_town(goal, assembly.graph, world, projection) if opts.use_ai_town_score else score_aog(goal, assembly.graph, world)
        trace = []
    else:
        search = PaperAOGSearch(
            world,
            seed=seed,
            include_ai_town=opts.include_ai_town,
            ai_town_projection=projection,
            use_ai_town_score=opts.use_ai_town_score,
            uniform_no_coord=opts.uniform_no_coord,
            no_hard_penalty=opts.no_hard_penalty,
        )
        result = search.run_with_bundle(
            goal,
            bundle,
            steps=opts.steps,
            temperature=opts.temperature,
            random_candidates=opts.random_candidates,
        )
        assembly = result.best_assembly
        score = result.best_breakdown
        trace = result.trace

    return {
        "method": method,
        "goal": goal,
        "assembly": assembly,
        "nl_clause": render_aog(goal, assembly.graph),
        "s_search": score,
        "search_trace": trace,
        "filter_stats": filter_stats,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", choices=["M", "B3", "B4", "B5"], default="M")
    parser.add_argument("--goal-id")
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--steps", type=int, default=20)
    parser.add_argument("--ablate-uniform-and-no-coord", action="store_true")
    parser.add_argument("--ablate-random-candidates", action="store_true")
    parser.add_argument("--ablate-no-hard-penalty", action="store_true")
    parser.add_argument("--ablate-and-only", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--out")
    args = parser.parse_args()

    config = load_config()
    world, projection = load_world_and_projection(config, include_ai_town=True)
    goals = load_goals(config)
    goal = next((item for item in goals if item.goal_id == args.goal_id), goals[0])
    tracker = CostTracker()
    client = LLMClient.from_config(tracker=tracker, dry_run=args.dry_run)
    product = run_method(
        args.method,
        goal,
        world,
        projection,
        seed=args.seed,
        client=client,
        options=SearchOptions(
            steps=args.steps,
            random_candidates=args.ablate_random_candidates,
            uniform_no_coord=args.ablate_uniform_and_no_coord,
            no_hard_penalty=args.ablate_no_hard_penalty,
            and_only=args.ablate_and_only,
        ),
    )
    data = {
        "method": args.method,
        "goal_id": goal.goal_id,
        "seed": args.seed,
        "nl_clause": product["nl_clause"],
        "aog": aog_to_dict(product["assembly"].graph),
        "s_search": to_plain_data(product["s_search"]),
        "search_trace": to_plain_data(product["search_trace"]),
        "filter_stats": product["filter_stats"],
    }
    if args.out:
        write_json(args.out, data)
    else:
        print(data["nl_clause"])
        print(data["s_search"])


if __name__ == "__main__":
    main()
