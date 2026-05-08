from __future__ import annotations

import math
import random
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Mapping, Tuple

from .aog_assembly import AOGAssembler, AssemblyResult
from .aog_scoring import AOGScoreBreakdown, AiTownAOGScoreBreakdown, score_aog, score_aog_with_ai_town
from .candidate_generators import CandidateBundle, SlotCandidate, generate_candidates
from .charter_aog import SlotType
from .representations import AtomicGoal
from .world_model import TongWorldModel


SEARCHABLE_SLOTS: Tuple[SlotType, ...] = (
    SlotType.EVENT_TRIGGER,
    SlotType.TIME_TRIGGER,
    SlotType.STATE_TRIGGER,
    SlotType.OBLIGATION,
    SlotType.PROHIBITION,
    SlotType.MIXED_NORM,
    SlotType.REQUIRED_ACTION,
    SlotType.FORBIDDEN_ACTION,
    SlotType.EVIDENCE_ATOM,
    SlotType.MULTI_EVIDENCE_AND,
    SlotType.MULTI_EVIDENCE_OR,
    SlotType.EXCEPTION,
    SlotType.ENFORCEMENT,
    SlotType.APPEAL,
    SlotType.TRIGGER_PARAMETER,
    SlotType.ENFORCEMENT_PARAMETER,
    SlotType.APPEAL_PARAMETER,
    SlotType.ROLE_SET,
    SlotType.SCENE_SET,
    SlotType.OBJECT_SET,
)


class MoveFamily(str, Enum):
    TRIGGER = "trigger"
    NORM = "norm"
    EVIDENCE = "evidence"
    PROCEDURE = "procedure"
    SCOPE = "scope"


class OperatorType(str, Enum):
    REPLACE_SLOT_CANDIDATE = "replace_slot_candidate"
    PARAMETER_ONLY_MOVE = "parameter_only_move"
    EVIDENCE_POLICY_SWAP = "evidence_policy_swap"
    COORDINATED_TRIGGER_EVIDENCE_MOVE = "coordinated_trigger_evidence_move"


MOVE_FAMILY_SLOTS: Dict[MoveFamily, Tuple[SlotType, ...]] = {
    MoveFamily.TRIGGER: (
        SlotType.EVENT_TRIGGER,
        SlotType.TIME_TRIGGER,
        SlotType.STATE_TRIGGER,
        SlotType.TRIGGER_PARAMETER,
    ),
    MoveFamily.NORM: (
        SlotType.OBLIGATION,
        SlotType.PROHIBITION,
        SlotType.MIXED_NORM,
        SlotType.REQUIRED_ACTION,
        SlotType.FORBIDDEN_ACTION,
    ),
    MoveFamily.EVIDENCE: (
        SlotType.EVIDENCE_ATOM,
        SlotType.MULTI_EVIDENCE_AND,
        SlotType.MULTI_EVIDENCE_OR,
    ),
    MoveFamily.PROCEDURE: (
        SlotType.EXCEPTION,
        SlotType.ENFORCEMENT,
        SlotType.APPEAL,
        SlotType.ENFORCEMENT_PARAMETER,
        SlotType.APPEAL_PARAMETER,
    ),
    MoveFamily.SCOPE: (
        SlotType.ROLE_SET,
        SlotType.SCENE_SET,
        SlotType.OBJECT_SET,
    ),
}


@dataclass
class AOGSearchTrace:
    step: int
    move_family: str
    operator_type: str
    slot_type: str
    candidate_label: str
    score: float
    accepted: bool


@dataclass
class AOGSearchResult:
    best_assembly: AssemblyResult
    best_breakdown: AOGScoreBreakdown | AiTownAOGScoreBreakdown
    trace: List[AOGSearchTrace]
    bundle: CandidateBundle


class AOGSearch:
    def __init__(
        self,
        world: TongWorldModel,
        seed: int = 23,
        *,
        include_ai_town: bool = False,
        ai_town_projection: Mapping[str, Any] | None = None,
        use_ai_town_score: bool = False,
    ) -> None:
        self.world = world
        self.random = random.Random(seed)
        self.assembler = AOGAssembler()
        self.include_ai_town = include_ai_town
        self.ai_town_projection = ai_town_projection
        self.use_ai_town_score = use_ai_town_score

    def _candidate_index(self, bundle: CandidateBundle) -> Dict[SlotType, List[SlotCandidate]]:
        index: Dict[SlotType, List[SlotCandidate]] = {}
        for slot_type, items in bundle.candidates.items():
            index[slot_type] = list(items)
        return index

    def _initial_preferred(self, bundle: CandidateBundle) -> Dict[SlotType, SlotCandidate]:
        preferred: Dict[SlotType, SlotCandidate] = {}
        for slot_type, items in bundle.candidates.items():
            preferred[slot_type] = max(items, key=lambda item: item.score_hint)
        return preferred

    def _base_breakdown(self, breakdown: AOGScoreBreakdown | AiTownAOGScoreBreakdown) -> AOGScoreBreakdown:
        return breakdown.base if isinstance(breakdown, AiTownAOGScoreBreakdown) else breakdown

    def _score(self, goal: AtomicGoal, assembly: AssemblyResult) -> AOGScoreBreakdown | AiTownAOGScoreBreakdown:
        if self.use_ai_town_score:
            return score_aog_with_ai_town(goal, assembly.graph, self.world, self.ai_town_projection)
        return score_aog(goal, assembly.graph, self.world)

    def _family_weights(self, breakdown: AOGScoreBreakdown | AiTownAOGScoreBreakdown) -> Dict[MoveFamily, float]:
        base = self._base_breakdown(breakdown)
        weights = {
            MoveFamily.TRIGGER: 1.0,
            MoveFamily.NORM: 1.0,
            MoveFamily.EVIDENCE: 1.0,
            MoveFamily.PROCEDURE: 1.0,
            MoveFamily.SCOPE: 0.6,
        }
        if base.executability < 0.95:
            weights[MoveFamily.TRIGGER] += 1.5
            weights[MoveFamily.NORM] += 0.8
        if base.world_grounding < 0.95:
            weights[MoveFamily.EVIDENCE] += 1.2
            weights[MoveFamily.SCOPE] += 0.8
        if base.procedural < 1.0:
            weights[MoveFamily.PROCEDURE] += 1.4
        if base.compatibility < 0.95:
            weights[MoveFamily.TRIGGER] += 0.6
            weights[MoveFamily.EVIDENCE] += 0.8
            weights[MoveFamily.PROCEDURE] += 0.8
        return weights

    def _choose_move_family(self, bundle: CandidateBundle, breakdown: AOGScoreBreakdown | AiTownAOGScoreBreakdown) -> MoveFamily:
        weights = self._family_weights(breakdown)
        families: List[MoveFamily] = []
        probs: List[float] = []
        for family, slots in MOVE_FAMILY_SLOTS.items():
            if any(bundle.get(slot) for slot in slots):
                families.append(family)
                probs.append(weights[family])
        return self.random.choices(families, weights=probs, k=1)[0]

    def _replace_slot_candidate(
        self,
        preferred: Dict[SlotType, SlotCandidate],
        bundle: CandidateBundle,
        breakdown: AOGScoreBreakdown | AiTownAOGScoreBreakdown,
    ) -> Tuple[OperatorType, MoveFamily, SlotType, SlotCandidate, Dict[SlotType, SlotCandidate]]:
        family = self._choose_move_family(bundle, breakdown)
        available_slots = [slot for slot in MOVE_FAMILY_SLOTS[family] if bundle.get(slot)]
        slot = self.random.choice(available_slots)
        candidates = bundle.get(slot)
        alternatives = [candidate for candidate in candidates if candidate != preferred.get(slot)]
        if not alternatives:
            alternatives = list(candidates)
        chosen = self.random.choice(alternatives)
        updated = dict(preferred)
        updated[slot] = chosen
        return OperatorType.REPLACE_SLOT_CANDIDATE, family, slot, chosen, updated

    def _parameter_only_move(
        self,
        preferred: Dict[SlotType, SlotCandidate],
        bundle: CandidateBundle,
    ) -> Tuple[OperatorType, MoveFamily, SlotType, SlotCandidate, Dict[SlotType, SlotCandidate]] | None:
        parameter_slots = [
            slot
            for slot in (SlotType.TRIGGER_PARAMETER, SlotType.ENFORCEMENT_PARAMETER, SlotType.APPEAL_PARAMETER)
            if bundle.get(slot)
        ]
        if not parameter_slots:
            return None
        slot = self.random.choice(parameter_slots)
        candidates = bundle.get(slot)
        alternatives = [candidate for candidate in candidates if candidate != preferred.get(slot)]
        if not alternatives:
            alternatives = list(candidates)
        chosen = self.random.choice(alternatives)
        updated = dict(preferred)
        updated[slot] = chosen
        family = MoveFamily.TRIGGER if slot == SlotType.TRIGGER_PARAMETER else MoveFamily.PROCEDURE
        return OperatorType.PARAMETER_ONLY_MOVE, family, slot, chosen, updated

    def _evidence_policy_swap(
        self,
        preferred: Dict[SlotType, SlotCandidate],
        bundle: CandidateBundle,
    ) -> Tuple[OperatorType, MoveFamily, SlotType, SlotCandidate, Dict[SlotType, SlotCandidate]] | None:
        evidence_policy_slots = [slot for slot in (SlotType.MULTI_EVIDENCE_AND, SlotType.MULTI_EVIDENCE_OR) if bundle.get(slot)]
        if not evidence_policy_slots:
            return None
        slot = self.random.choice(evidence_policy_slots)
        candidates = bundle.get(slot)
        alternatives = [candidate for candidate in candidates if candidate != preferred.get(slot)]
        if not alternatives:
            alternatives = list(candidates)
        chosen = self.random.choice(alternatives)
        updated = dict(preferred)
        updated[slot] = chosen
        return OperatorType.EVIDENCE_POLICY_SWAP, MoveFamily.EVIDENCE, slot, chosen, updated

    def _coordinated_trigger_evidence_move(
        self,
        preferred: Dict[SlotType, SlotCandidate],
        bundle: CandidateBundle,
    ) -> Tuple[OperatorType, MoveFamily, SlotType, SlotCandidate, Dict[SlotType, SlotCandidate]] | None:
        trigger_slots = [slot for slot in (SlotType.EVENT_TRIGGER, SlotType.TIME_TRIGGER, SlotType.STATE_TRIGGER) if bundle.get(slot)]
        evidence_slots = [slot for slot in (SlotType.EVIDENCE_ATOM, SlotType.MULTI_EVIDENCE_AND, SlotType.MULTI_EVIDENCE_OR) if bundle.get(slot)]
        if not trigger_slots or not evidence_slots:
            return None
        trigger_slot = self.random.choice(trigger_slots)
        evidence_slot = self.random.choice(evidence_slots)
        trigger_candidates = bundle.get(trigger_slot)
        evidence_candidates = bundle.get(evidence_slot)
        trigger_choice = self.random.choice(trigger_candidates)
        evidence_choice = self.random.choice(evidence_candidates)
        updated = dict(preferred)
        updated[trigger_slot] = trigger_choice
        updated[evidence_slot] = evidence_choice
        synthetic = SlotCandidate(
            slot_type=trigger_slot,
            label=f"{trigger_choice.label} + {evidence_choice.label}",
            payloads=trigger_choice.payloads + evidence_choice.payloads,
            source="coordinated",
            score_hint=(trigger_choice.score_hint + evidence_choice.score_hint) / 2,
        )
        return OperatorType.COORDINATED_TRIGGER_EVIDENCE_MOVE, MoveFamily.TRIGGER, trigger_slot, synthetic, updated

    def _propose(
        self,
        preferred: Dict[SlotType, SlotCandidate],
        bundle: CandidateBundle,
        breakdown: AOGScoreBreakdown | AiTownAOGScoreBreakdown,
    ) -> Tuple[OperatorType, MoveFamily, SlotType, SlotCandidate, Dict[SlotType, SlotCandidate]]:
        operators = [
            lambda: self._parameter_only_move(preferred, bundle),
            lambda: self._evidence_policy_swap(preferred, bundle),
            lambda: self._coordinated_trigger_evidence_move(preferred, bundle),
            lambda: self._replace_slot_candidate(preferred, bundle, breakdown),
        ]
        self.random.shuffle(operators)
        for operator in operators:
            result = operator()
            if result is not None:
                return result
        return self._replace_slot_candidate(preferred, bundle, breakdown)

    def run(self, goal: AtomicGoal, steps: int = 60, temperature: float = 0.08) -> AOGSearchResult:
        bundle = generate_candidates(
            goal,
            self.world,
            include_ai_town=self.include_ai_town,
            ai_town_projection=self.ai_town_projection,
        )
        preferred = self._initial_preferred(bundle)
        current = self.assembler.assemble(goal, bundle, preferred=preferred)
        current_score = self._score(goal, current)
        best = current
        best_score = current_score
        trace: List[AOGSearchTrace] = [
            AOGSearchTrace(step=0, move_family="seed", operator_type="seed", slot_type="seed", candidate_label="initial best-by-hint", score=current_score.total, accepted=True)
        ]

        for step in range(1, steps + 1):
            operator_type, family, slot, chosen, proposal_pref = self._propose(preferred, bundle, current_score)
            proposal = self.assembler.assemble(goal, bundle, preferred=proposal_pref)
            proposal_score = self._score(goal, proposal)
            delta = proposal_score.total - current_score.total
            accept = delta >= 0 or self.random.random() < math.exp(delta / max(temperature, 1e-6))
            if accept:
                preferred = proposal_pref
                current = proposal
                current_score = proposal_score
                if proposal_score.total > best_score.total:
                    best = proposal
                    best_score = proposal_score
            trace.append(
                AOGSearchTrace(
                    step=step,
                    move_family=family.value,
                    operator_type=operator_type.value,
                    slot_type=slot.value,
                    candidate_label=chosen.label,
                    score=proposal_score.total,
                    accepted=accept,
                )
            )

        return AOGSearchResult(best_assembly=best, best_breakdown=best_score, trace=trace, bundle=bundle)
