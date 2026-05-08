from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple


VALUE_DIMENSIONS: Tuple[str, ...] = (
    "order",
    "fairness",
    "efficiency",
    "autonomy",
    "safety",
)


@dataclass(frozen=True)
class AtomicGoal:
    goal_id: str
    name: str
    category: str
    intent: str
    organization_type: str
    scene_tags: Tuple[str, ...]
    roles: Tuple[str, ...]
    objects: Tuple[str, ...]
    preferred_values: Dict[str, float]
    required_actions: Tuple[str, ...] = ()
    forbidden_actions: Tuple[str, ...] = ()
    required_observables: Tuple[str, ...] = ()
    required_evidence: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ClauseNode:
    node_id: str
    node_type: str
    payload: str


@dataclass(frozen=True)
class ClauseEdge:
    source: str
    relation: str
    target: str


@dataclass
class ClauseGraph:
    clause_id: str
    title: str
    nodes: List[ClauseNode] = field(default_factory=list)
    edges: List[ClauseEdge] = field(default_factory=list)
    value_vector: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, object] = field(default_factory=dict)

    def node_payloads(self, node_type: str) -> Tuple[str, ...]:
        return tuple(node.payload for node in self.nodes if node.node_type == node_type)

    def clone(self) -> "ClauseGraph":
        return ClauseGraph(
            clause_id=self.clause_id,
            title=self.title,
            nodes=list(self.nodes),
            edges=list(self.edges),
            value_vector=dict(self.value_vector),
            metadata=dict(self.metadata),
        )

    def render_structured_text(self) -> str:
        lines = [f"Clause: {self.title}"]
        sections = [
            ("Scope", "scope"),
            ("Trigger", "trigger"),
            ("Required", "required_action"),
            ("Forbidden", "forbidden_action"),
            ("Evidence", "evidence"),
            ("Exception", "exception"),
            ("Enforcement", "enforcement"),
            ("Appeal", "appeal"),
        ]
        for label, node_type in sections:
            payloads = self.node_payloads(node_type)
            if payloads:
                lines.append(f"- {label}: " + "; ".join(payloads))
        if self.value_vector:
            compact = ", ".join(f"{k}={v:.2f}" for k, v in sorted(self.value_vector.items()))
            lines.append(f"- ValueVector: {compact}")
        return "\n".join(lines)


def normalize_value_vector(raw: Dict[str, float]) -> Dict[str, float]:
    return {dim: float(raw.get(dim, 0.0)) for dim in VALUE_DIMENSIONS}


def cosine_like_similarity(lhs: Dict[str, float], rhs: Dict[str, float]) -> float:
    lhs_norm = normalize_value_vector(lhs)
    rhs_norm = normalize_value_vector(rhs)
    dot = sum(lhs_norm[d] * rhs_norm[d] for d in VALUE_DIMENSIONS)
    lhs_mag = sum(lhs_norm[d] ** 2 for d in VALUE_DIMENSIONS) ** 0.5
    rhs_mag = sum(rhs_norm[d] ** 2 for d in VALUE_DIMENSIONS) ** 0.5
    if lhs_mag == 0 or rhs_mag == 0:
        return 0.0
    return dot / (lhs_mag * rhs_mag)


def make_node(node_type: str, payload: str, index: int) -> ClauseNode:
    return ClauseNode(node_id=f"{node_type}_{index}", node_type=node_type, payload=payload)


def add_payloads(graph: ClauseGraph, node_type: str, payloads: Sequence[str]) -> None:
    next_index = sum(1 for node in graph.nodes if node.node_type == node_type)
    for payload in payloads:
        graph.nodes.append(make_node(node_type, payload, next_index))
        next_index += 1

