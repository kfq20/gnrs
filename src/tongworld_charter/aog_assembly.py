from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Sequence

from .candidate_generators import CandidateBundle, SlotCandidate, generate_candidates
from .charter_aog import (
    AOGNode,
    CharterAOG,
    NodeIdFactory,
    NodeKind,
    SelectionMode,
    SlotType,
    build_charter_aog_skeleton,
    make_terminal,
)
from .representations import AtomicGoal
from .world_model import TongWorldModel


SCOPE_COMPONENTS = (SlotType.ROLE_SET, SlotType.SCENE_SET, SlotType.OBJECT_SET)
TRIGGER_COMPONENTS = (SlotType.EVENT_TRIGGER, SlotType.TIME_TRIGGER, SlotType.STATE_TRIGGER)
NORM_COMPONENTS = (SlotType.OBLIGATION, SlotType.PROHIBITION, SlotType.MIXED_NORM)
EVIDENCE_COMPONENTS = (SlotType.SINGLE_EVIDENCE, SlotType.MULTI_EVIDENCE_AND, SlotType.MULTI_EVIDENCE_OR)
PROCEDURE_COMPONENTS = (SlotType.EXCEPTION_BRANCH, SlotType.ENFORCEMENT_BRANCH, SlotType.APPEAL_BRANCH)
PARAMETER_COMPONENTS = (SlotType.TRIGGER_PARAMETER, SlotType.ENFORCEMENT_PARAMETER, SlotType.APPEAL_PARAMETER)


@dataclass
class AssemblyDecision:
    slot_type: SlotType
    chosen: List[SlotCandidate] = field(default_factory=list)


@dataclass
class AssemblyResult:
    graph: CharterAOG
    decisions: Dict[SlotType, AssemblyDecision]


class AOGAssembler:
    def __init__(self) -> None:
        self.ids = NodeIdFactory()

    def assemble(
        self,
        goal: AtomicGoal,
        bundle: CandidateBundle,
        preferred: Dict[SlotType, SlotCandidate] | None = None,
    ) -> AssemblyResult:
        graph = build_charter_aog_skeleton(clause_id=f"aog_{goal.goal_id}", title=goal.name)
        graph.value_vector = dict(goal.preferred_values)
        graph.metadata["goal_id"] = goal.goal_id
        graph.metadata["goal_category"] = goal.category
        graph.metadata["preferred_slots"] = sorted((preferred or {}).keys(), key=lambda slot: slot.value)

        decisions: Dict[SlotType, AssemblyDecision] = {}

        scope_node = self._find_top_slot(graph, SlotType.SCOPE)
        trigger_node = self._find_top_slot(graph, SlotType.TRIGGER)
        norm_node = self._find_top_slot(graph, SlotType.NORM_BODY)
        evidence_node = self._find_top_slot(graph, SlotType.EVIDENCE_POLICY)
        procedure_node = self._find_top_slot(graph, SlotType.PROCEDURE)

        self._attach_scope(graph, scope_node.node_id, bundle, decisions, preferred or {})
        self._attach_trigger(graph, trigger_node.node_id, bundle, decisions, preferred or {})
        self._attach_norm(graph, norm_node.node_id, bundle, decisions, preferred or {})
        self._attach_evidence(graph, evidence_node.node_id, bundle, decisions, preferred or {})
        self._attach_procedure(graph, procedure_node.node_id, bundle, decisions, preferred or {})
        self._attach_parameters(graph, bundle, decisions, preferred or {})

        return AssemblyResult(graph=graph, decisions=decisions)

    def _find_top_slot(self, graph: CharterAOG, slot_type: SlotType) -> AOGNode:
        for node in graph.nodes.values():
            if node.slot_type == slot_type:
                return node
        raise KeyError(slot_type)

    def _choose_best(
        self,
        bundle: CandidateBundle,
        slot_types: Sequence[SlotType],
        preferred: Dict[SlotType, SlotCandidate],
    ) -> List[SlotCandidate]:
        for slot_type in slot_types:
            if slot_type in preferred:
                return [preferred[slot_type]]
        items: List[SlotCandidate] = []
        for slot_type in slot_types:
            items.extend(bundle.get(slot_type))
        if not items:
            return []
        best = max(items, key=lambda item: item.score_hint)
        return [best]

    def _attach_scope(
        self,
        graph: CharterAOG,
        parent_id: str,
        bundle: CandidateBundle,
        decisions: Dict[SlotType, AssemblyDecision],
        preferred: Dict[SlotType, SlotCandidate],
    ) -> None:
        scope_and = self._add_internal(graph, parent_id, SlotType.SCOPE, NodeKind.AND, "ScopeAND", prefix="scope_and")
        for slot_type in SCOPE_COMPONENTS:
            selected = self._choose_best(bundle, [slot_type], preferred)
            if not selected:
                continue
            decisions[slot_type] = AssemblyDecision(slot_type=slot_type, chosen=selected)
            candidate = selected[0]
            terminal_group = self._add_internal(graph, scope_and.node_id, slot_type, NodeKind.AND, candidate.label, prefix=f"{slot_type.value}_group")
            self._attach_payload_terminals(graph, terminal_group.node_id, slot_type, candidate)

    def _attach_trigger(
        self,
        graph: CharterAOG,
        parent_id: str,
        bundle: CandidateBundle,
        decisions: Dict[SlotType, AssemblyDecision],
        preferred: Dict[SlotType, SlotCandidate],
    ) -> None:
        selected = self._choose_best(bundle, TRIGGER_COMPONENTS, preferred)
        if not selected:
            return
        candidate = selected[0]
        decisions[SlotType.TRIGGER] = AssemblyDecision(slot_type=SlotType.TRIGGER, chosen=selected)
        branch = self._add_internal(
            graph,
            parent_id,
            candidate.slot_type,
            self._payload_group_kind(candidate),
            candidate.label,
            selection_mode=candidate.selection_mode,
        )
        self._attach_payload_terminals(graph, branch.node_id, candidate.slot_type, candidate)

    def _attach_norm(
        self,
        graph: CharterAOG,
        parent_id: str,
        bundle: CandidateBundle,
        decisions: Dict[SlotType, AssemblyDecision],
        preferred: Dict[SlotType, SlotCandidate],
    ) -> None:
        selected = self._choose_best(bundle, NORM_COMPONENTS, preferred)
        if not selected:
            return
        candidate = selected[0]
        decisions[SlotType.NORM_BODY] = AssemblyDecision(slot_type=SlotType.NORM_BODY, chosen=selected)
        branch = self._add_internal(
            graph,
            parent_id,
            candidate.slot_type,
            self._payload_group_kind(candidate),
            candidate.label,
            selection_mode=candidate.selection_mode,
        )
        self._attach_payload_terminals(graph, branch.node_id, candidate.slot_type, candidate)

        if candidate.slot_type == SlotType.MIXED_NORM:
            for extra_slot in (SlotType.REQUIRED_ACTION, SlotType.FORBIDDEN_ACTION):
                extras = bundle.get(extra_slot)
                if extras:
                    chosen_extra = preferred.get(extra_slot, max(extras, key=lambda item: item.score_hint))
                    decisions.setdefault(extra_slot, AssemblyDecision(slot_type=extra_slot, chosen=[])).chosen.append(chosen_extra)
                    self._attach_payload_terminals(graph, branch.node_id, extra_slot, chosen_extra)

    def _attach_evidence(
        self,
        graph: CharterAOG,
        parent_id: str,
        bundle: CandidateBundle,
        decisions: Dict[SlotType, AssemblyDecision],
        preferred: Dict[SlotType, SlotCandidate],
    ) -> None:
        policy = self._choose_best(bundle, EVIDENCE_COMPONENTS, preferred)
        atoms = self._choose_best(bundle, [SlotType.EVIDENCE_ATOM], preferred)
        if policy:
            decisions[SlotType.EVIDENCE_POLICY] = AssemblyDecision(slot_type=SlotType.EVIDENCE_POLICY, chosen=policy)
            branch = self._add_internal(
                graph,
                parent_id,
                policy[0].slot_type,
                self._payload_group_kind(policy[0]),
                policy[0].label,
                selection_mode=policy[0].selection_mode,
            )
        else:
            branch = self._add_internal(graph, parent_id, SlotType.EVIDENCE_POLICY, NodeKind.AND, "EvidenceAtomsOnly", prefix="evidence_policy_and")
        if atoms:
            decisions[SlotType.EVIDENCE_ATOM] = AssemblyDecision(slot_type=SlotType.EVIDENCE_ATOM, chosen=atoms)
            self._attach_payload_terminals(graph, branch.node_id, SlotType.EVIDENCE_ATOM, atoms[0])

    def _attach_procedure(
        self,
        graph: CharterAOG,
        parent_id: str,
        bundle: CandidateBundle,
        decisions: Dict[SlotType, AssemblyDecision],
        preferred: Dict[SlotType, SlotCandidate],
    ) -> None:
        proc_and = self._add_internal(graph, parent_id, SlotType.PROCEDURE, NodeKind.AND, "ProcedureAND", prefix="procedure_and")
        branch_map = {
            SlotType.EXCEPTION_BRANCH: [SlotType.EXCEPTION],
            SlotType.ENFORCEMENT_BRANCH: [SlotType.ENFORCEMENT],
            SlotType.APPEAL_BRANCH: [SlotType.APPEAL],
        }
        for branch_slot, leaf_slots in branch_map.items():
            branch_node = self._add_internal(graph, proc_and.node_id, branch_slot, NodeKind.OR, branch_slot.value, selection_mode=SelectionMode.SET)
            selected = self._choose_best(bundle, leaf_slots, preferred)
            if not selected:
                continue
            decisions[branch_slot] = AssemblyDecision(slot_type=branch_slot, chosen=selected)
            candidate = selected[0]
            selected_group = self._add_internal(
                graph,
                branch_node.node_id,
                candidate.slot_type,
                self._payload_group_kind(candidate),
                candidate.label,
                selection_mode=candidate.selection_mode,
                prefix=f"{candidate.slot_type.value}_group",
            )
            self._attach_payload_terminals(graph, selected_group.node_id, candidate.slot_type, candidate)

    def _attach_parameters(
        self,
        graph: CharterAOG,
        bundle: CandidateBundle,
        decisions: Dict[SlotType, AssemblyDecision],
        preferred: Dict[SlotType, SlotCandidate],
    ) -> None:
        # 把参数 OR 挂到各自的"逻辑父"子树下，而不是 ROOT。
        # 这样图结构反映真实归属：触发参数属于触发块、惩处阈值属于惩处分支、申诉窗口属于申诉分支。
        # 找不到逻辑父时退回 ROOT（防御性）。
        parent_slots_for: Dict[SlotType, Sequence[SlotType]] = {
            SlotType.TRIGGER_PARAMETER: (
                SlotType.EVENT_TRIGGER,
                SlotType.TIME_TRIGGER,
                SlotType.STATE_TRIGGER,
                SlotType.TRIGGER,
            ),
            SlotType.ENFORCEMENT_PARAMETER: (SlotType.ENFORCEMENT, SlotType.ENFORCEMENT_BRANCH),
            SlotType.APPEAL_PARAMETER: (SlotType.APPEAL, SlotType.APPEAL_BRANCH),
        }
        for slot_type in PARAMETER_COMPONENTS:
            selected = self._choose_best(bundle, [slot_type], preferred)
            if not selected:
                continue
            candidate = selected[0]
            decisions[slot_type] = AssemblyDecision(slot_type=slot_type, chosen=selected)

            target_parent_slots = parent_slots_for.get(slot_type, ())
            parent_id: str = graph.root_id
            for target_parent_slot in target_parent_slots:
                parent_node = self._find_node_by_slot(graph, target_parent_slot)
                if parent_node is not None:
                    parent_id = parent_node.node_id
                    break

            branch = self._add_internal(
                graph,
                parent_id,
                slot_type,
                NodeKind.OR,
                candidate.label,
                selection_mode=SelectionMode.EXCLUSIVE,
                prefix=f"{slot_type.value}_branch",
            )
            self._attach_parameter_terminals(graph, branch.node_id, slot_type, candidate)

    def _find_node_by_slot(self, graph: CharterAOG, slot_type: SlotType) -> AOGNode | None:
        # In insertion order this prefers the selected group before terminals
        # for slots such as enforcement/appeal.
        for node in graph.nodes.values():
            if node.slot_type == slot_type:
                return node
        return None

    def _payload_group_kind(self, candidate: SlotCandidate) -> NodeKind:
        """Kind for the already-selected candidate's payload composition.

        The parent slot may be OR because it chooses between candidate families.
        Once one candidate is selected, its payloads are usually a set that must
        be realized together. Evidence policy is the main exception where the
        selected policy explicitly controls AND-vs-OR composition.
        """
        if candidate.slot_type == SlotType.MULTI_EVIDENCE_OR:
            return NodeKind.OR
        if candidate.selection_mode == SelectionMode.EXCLUSIVE:
            return NodeKind.OR
        return NodeKind.AND

    def _add_internal(
        self,
        graph: CharterAOG,
        parent_id: str,
        slot_type: SlotType,
        kind: NodeKind,
        label: str,
        selection_mode: SelectionMode | None = None,
        prefix: str | None = None,
    ) -> AOGNode:
        node = AOGNode(
            node_id=self.ids.next(prefix or slot_type.value),
            kind=kind,
            slot_type=slot_type,
            label=label,
            selection_mode=selection_mode,
            payload={},
        )
        graph.add_node(node)
        graph.add_edge(parent_id, "contains", node.node_id)
        return node

    def _attach_payload_terminals(self, graph: CharterAOG, parent_id: str, slot_type: SlotType, candidate: SlotCandidate) -> None:
        payload_slot = self._terminal_slot_for(slot_type)
        for payload in candidate.payloads:
            node = make_terminal(
                node_id=self.ids.next(payload_slot.value),
                slot_type=payload_slot,
                label=payload,
                payload={"source": candidate.source, "score_hint": candidate.score_hint, **candidate.metadata},
            )
            graph.add_node(node)
            graph.add_edge(parent_id, "contains", node.node_id)

    def _attach_parameter_terminals(self, graph: CharterAOG, parent_id: str, slot_type: SlotType, candidate: SlotCandidate) -> None:
        parameter_name = str(candidate.metadata.get("parameter_name", slot_type.value))
        for payload in candidate.payloads:
            node = make_terminal(
                node_id=self.ids.next(SlotType.PARAMETER.value),
                slot_type=SlotType.PARAMETER,
                label=payload,
                payload={"parameter_name": parameter_name, "source": candidate.source, "score_hint": candidate.score_hint},
            )
            graph.add_node(node)
            graph.add_edge(parent_id, "binds_parameter", node.node_id)
            if "=" in payload:
                _, value = payload.split("=", 1)
                graph.parameters[parameter_name] = value

    def _terminal_slot_for(self, slot_type: SlotType) -> SlotType:
        mapping = {
            SlotType.ROLE_SET: SlotType.ROLE_SET,
            SlotType.SCENE_SET: SlotType.SCENE_SET,
            SlotType.OBJECT_SET: SlotType.OBJECT_SET,
            SlotType.EVENT_TRIGGER: SlotType.EVENT_TRIGGER,
            SlotType.TIME_TRIGGER: SlotType.TIME_TRIGGER,
            SlotType.STATE_TRIGGER: SlotType.STATE_TRIGGER,
            SlotType.OBLIGATION: SlotType.REQUIRED_ACTION,
            SlotType.PROHIBITION: SlotType.FORBIDDEN_ACTION,
            SlotType.MIXED_NORM: SlotType.TEXT_ATOM,
            SlotType.REQUIRED_ACTION: SlotType.REQUIRED_ACTION,
            SlotType.FORBIDDEN_ACTION: SlotType.FORBIDDEN_ACTION,
            SlotType.SINGLE_EVIDENCE: SlotType.EVIDENCE_ATOM,
            SlotType.MULTI_EVIDENCE_AND: SlotType.EVIDENCE_ATOM,
            SlotType.MULTI_EVIDENCE_OR: SlotType.EVIDENCE_ATOM,
            SlotType.EVIDENCE_ATOM: SlotType.EVIDENCE_ATOM,
            SlotType.EXCEPTION: SlotType.EXCEPTION,
            SlotType.ENFORCEMENT: SlotType.ENFORCEMENT,
            SlotType.APPEAL: SlotType.APPEAL,
        }
        return mapping.get(slot_type, SlotType.TEXT_ATOM)


def assemble_initial_aog(goal: AtomicGoal, world: TongWorldModel) -> AssemblyResult:
    bundle = generate_candidates(goal, world)
    return AOGAssembler().assemble(goal, bundle)
