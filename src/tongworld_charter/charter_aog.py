from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Iterable, List, Optional, Tuple


class NodeKind(str, Enum):
    CLAUSE_ROOT = "clause_root"
    AND = "and"
    OR = "or"
    TERMINAL = "terminal"


class SelectionMode(str, Enum):
    EXCLUSIVE = "exclusive"
    SET = "set"
    OPTIONAL = "optional"


class SlotType(str, Enum):
    SCOPE = "scope"
    TRIGGER = "trigger"
    NORM_BODY = "norm_body"
    EVIDENCE_POLICY = "evidence_policy"
    PROCEDURE = "procedure"
    ROLE_SET = "role_set"
    SCENE_SET = "scene_set"
    OBJECT_SET = "object_set"
    EVENT_TRIGGER = "event_trigger"
    TIME_TRIGGER = "time_trigger"
    STATE_TRIGGER = "state_trigger"
    OBLIGATION = "obligation"
    PROHIBITION = "prohibition"
    MIXED_NORM = "mixed_norm"
    REQUIRED_ACTION = "required_action"
    FORBIDDEN_ACTION = "forbidden_action"
    SINGLE_EVIDENCE = "single_evidence"
    MULTI_EVIDENCE_AND = "multi_evidence_and"
    MULTI_EVIDENCE_OR = "multi_evidence_or"
    EVIDENCE_ATOM = "evidence_atom"
    EXCEPTION_BRANCH = "exception_branch"
    EXCEPTION = "exception"
    ENFORCEMENT_BRANCH = "enforcement_branch"
    ENFORCEMENT = "enforcement"
    APPEAL_BRANCH = "appeal_branch"
    APPEAL = "appeal"
    TRIGGER_PARAMETER = "trigger_parameter"
    ENFORCEMENT_PARAMETER = "enforcement_parameter"
    APPEAL_PARAMETER = "appeal_parameter"
    PARAMETER = "parameter"
    VALUE = "value"
    TEXT_ATOM = "text_atom"


@dataclass(frozen=True)
class AOGEdge:
    source: str
    relation: str
    target: str


@dataclass
class AOGNode:
    node_id: str
    kind: NodeKind
    slot_type: SlotType
    label: str
    children: List[str] = field(default_factory=list)
    selection_mode: Optional[SelectionMode] = None
    payload: Optional[Dict[str, object]] = None


@dataclass
class CharterAOG:
    clause_id: str
    title: str
    root_id: str
    nodes: Dict[str, AOGNode] = field(default_factory=dict)
    edges: List[AOGEdge] = field(default_factory=list)
    parameters: Dict[str, object] = field(default_factory=dict)
    value_vector: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, object] = field(default_factory=dict)

    def add_node(self, node: AOGNode) -> None:
        self.nodes[node.node_id] = node

    def add_edge(self, source: str, relation: str, target: str) -> None:
        self.edges.append(AOGEdge(source=source, relation=relation, target=target))
        if source in self.nodes:
            self.nodes[source].children.append(target)

    def get(self, node_id: str) -> AOGNode:
        return self.nodes[node_id]

    def iter_children(self, node_id: str) -> Iterable[AOGNode]:
        for child_id in self.nodes[node_id].children:
            yield self.nodes[child_id]

    def to_mermaid_lines(self) -> List[str]:
        lines = ["graph TD"]
        for node in self.nodes.values():
            label = f"{node.slot_type.value}:{node.label}".replace('"', "'")
            lines.append(f"    {node.node_id}[\"{label}\"]")
        for edge in self.edges:
            lines.append(f"    {edge.source} -->|{edge.relation}| {edge.target}")
        return lines


class NodeIdFactory:
    def __init__(self) -> None:
        self.counts: Dict[str, int] = {}

    def next(self, prefix: str) -> str:
        current = self.counts.get(prefix, 0)
        self.counts[prefix] = current + 1
        return f"{prefix}_{current}"


TOP_LEVEL_SLOTS: Tuple[SlotType, ...] = (
    SlotType.SCOPE,
    SlotType.TRIGGER,
    SlotType.NORM_BODY,
    SlotType.EVIDENCE_POLICY,
    SlotType.PROCEDURE,
)


def build_charter_aog_skeleton(clause_id: str, title: str) -> CharterAOG:
    ids = NodeIdFactory()
    root = AOGNode(
        node_id=ids.next("root"),
        kind=NodeKind.CLAUSE_ROOT,
        slot_type=SlotType.TEXT_ATOM,
        label=title,
    )
    graph = CharterAOG(clause_id=clause_id, title=title, root_id=root.node_id)
    graph.add_node(root)

    top_and = AOGNode(
        node_id=ids.next("and"),
        kind=NodeKind.AND,
        slot_type=SlotType.TEXT_ATOM,
        label="ClauseAND",
    )
    graph.add_node(top_and)
    graph.add_edge(root.node_id, "expands_to", top_and.node_id)

    for slot in TOP_LEVEL_SLOTS:
        slot_node = AOGNode(
            node_id=ids.next(slot.value),
            kind=NodeKind.AND if slot in (SlotType.SCOPE, SlotType.PROCEDURE) else NodeKind.OR,
            slot_type=slot,
            label=slot.value,
            selection_mode=SelectionMode.EXCLUSIVE if slot in (SlotType.TRIGGER, SlotType.NORM_BODY, SlotType.EVIDENCE_POLICY) else None,
        )
        graph.add_node(slot_node)
        graph.add_edge(top_and.node_id, "contains", slot_node.node_id)

    return graph


def make_terminal(node_id: str, slot_type: SlotType, label: str, payload: Optional[Dict[str, object]] = None) -> AOGNode:
    return AOGNode(
        node_id=node_id,
        kind=NodeKind.TERMINAL,
        slot_type=slot_type,
        label=label,
        payload=payload or {},
    )
