from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Sequence, Tuple

from .representations import AtomicGoal, ClauseGraph, add_payloads
from .scoring import ScoreBreakdown, score_clause
from .world_model import TongWorldModel, build_seed_clause


@dataclass
class SearchTrace:
    step: int
    operation: str
    score: float
    accepted: bool
    title: str


@dataclass
class SearchResult:
    best_clause: ClauseGraph
    best_breakdown: ScoreBreakdown
    trace: List[SearchTrace]
    sampled: List[Tuple[ClauseGraph, ScoreBreakdown]]


class ClauseSearch:
    def __init__(self, world: TongWorldModel, seed: int = 7) -> None:
        self.world = world
        self.random = random.Random(seed)

    def propose(self, goal: AtomicGoal, clause: ClauseGraph) -> Tuple[str, ClauseGraph]:
        proposal = clause.clone()
        ops = [
            self._add_missing_required_action,
            self._add_missing_evidence,
            self._add_exception,
            self._add_appeal,
            self._adjust_value_vector,
            self._strengthen_enforcement,
        ]
        op = self.random.choice(ops)
        return op(goal, proposal)

    def run(self, goal: AtomicGoal, steps: int = 80, temperature: float = 0.08) -> SearchResult:
        current = build_seed_clause(goal)
        current_score = score_clause(goal, current, self.world)
        best = current.clone()
        best_score = current_score
        trace = [SearchTrace(step=0, operation="seed", score=current_score.total, accepted=True, title=current.title)]
        sampled = [(current.clone(), current_score)]

        for step in range(1, steps + 1):
            operation, proposal = self.propose(goal, current)
            proposal_score = score_clause(goal, proposal, self.world)
            delta = proposal_score.total - current_score.total
            accept = delta >= 0 or self.random.random() < math.exp(delta / max(temperature, 1e-6))
            if accept:
                current, current_score = proposal, proposal_score
                sampled.append((current.clone(), current_score))
                if current_score.total > best_score.total:
                    best, best_score = current.clone(), current_score
            trace.append(
                SearchTrace(
                    step=step,
                    operation=operation,
                    score=proposal_score.total,
                    accepted=accept,
                    title=proposal.title,
                )
            )
        return SearchResult(best_clause=best, best_breakdown=best_score, trace=trace, sampled=sampled)

    def _add_missing_required_action(self, goal: AtomicGoal, clause: ClauseGraph) -> Tuple[str, ClauseGraph]:
        payloads = clause.node_payloads("required_action")
        missing = [action for action in goal.required_actions if not any(action in payload for payload in payloads)]
        if not missing:
            return self._strengthen_enforcement(goal, clause)
        add_payloads(clause, "required_action", [f"members must {missing[0]} according to organization procedure"])
        return "add_missing_required_action", clause

    def _add_missing_evidence(self, goal: AtomicGoal, clause: ClauseGraph) -> Tuple[str, ClauseGraph]:
        payloads = set(clause.node_payloads("evidence"))
        missing = [e for e in goal.required_evidence if e not in payloads]
        if not missing:
            if goal.required_observables:
                missing = [o for o in goal.required_observables if o not in payloads]
        if not missing:
            evidence = self.random.choice(self.world.evidence_channels)
            add_payloads(clause, "evidence", [evidence])
            return "add_extra_evidence", clause
        add_payloads(clause, "evidence", [missing[0]])
        return "add_missing_evidence", clause

    def _add_exception(self, goal: AtomicGoal, clause: ClauseGraph) -> Tuple[str, ClauseGraph]:
        current = clause.node_payloads("exception")
        candidate = [
            "force majeure recorded in state_log",
            "task conflict approved by manager",
            "severe fatigue or injury evidenced in state_log",
        ]
        for item in candidate:
            if item not in current:
                add_payloads(clause, "exception", [item])
                return "add_exception", clause
        return self._adjust_value_vector(goal, clause)

    def _add_appeal(self, goal: AtomicGoal, clause: ClauseGraph) -> Tuple[str, ClauseGraph]:
        current = clause.node_payloads("appeal")
        if "secondary review by organization committee" in current:
            return self._adjust_value_vector(goal, clause)
        if current:
            add_payloads(clause, "appeal", ["secondary review by organization committee"])
            return "strengthen_appeal", clause
        add_payloads(clause, "appeal", ["appeal within 24 hours through organization review"])
        return "add_appeal", clause

    def _adjust_value_vector(self, goal: AtomicGoal, clause: ClauseGraph) -> Tuple[str, ClauseGraph]:
        for key, target in goal.preferred_values.items():
            current = clause.value_vector.get(key, 0.0)
            clause.value_vector[key] = round(current + 0.35 * (target - current), 3)
        return "adjust_value_vector", clause

    def _strengthen_enforcement(self, goal: AtomicGoal, clause: ClauseGraph) -> Tuple[str, ClauseGraph]:
        candidate = "graded sanction with restoration before exclusion"
        if candidate not in clause.node_payloads("enforcement"):
            add_payloads(clause, "enforcement", [candidate])
        return "strengthen_enforcement", clause
