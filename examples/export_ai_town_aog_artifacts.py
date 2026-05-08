"""Export presentation-ready AI-town AOG tree artifacts.

This script renders representative AI-town grounded AOG examples as actual
root-to-terminal tree SVGs. It is dependency-free and can be regenerated with:

    PYTHONPATH=src python3 examples/export_ai_town_aog_artifacts.py
"""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import sys
from dataclasses import dataclass
from textwrap import wrap
from typing import Dict, Mapping, Sequence

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tongworld_charter.ai_town_adapter import (  # noqa: E402
    build_ai_town_native_goals,
    build_ai_town_world_model,
    load_ai_town_projection,
)
from tongworld_charter.aog_assembly import AOGAssembler  # noqa: E402
from tongworld_charter.aog_scoring import score_aog_with_ai_town  # noqa: E402
from tongworld_charter.candidate_generators import generate_candidates  # noqa: E402
from tongworld_charter.charter_aog import NodeKind, SlotType  # noqa: E402


DEFAULT_GOALS = ("AITOWN-G001", "AITOWN-G002", "AITOWN-G005")
OUT_DIR = ROOT / "docs" / "generated"

SLOT_ZH = {
    SlotType.SCOPE: "适用范围",
    SlotType.TRIGGER: "触发",
    SlotType.NORM_BODY: "规范主体",
    SlotType.EVIDENCE_POLICY: "证据策略",
    SlotType.PROCEDURE: "程序",
    SlotType.ROLE_SET: "角色",
    SlotType.SCENE_SET: "场景",
    SlotType.OBJECT_SET: "对象",
    SlotType.EVENT_TRIGGER: "事件触发",
    SlotType.REQUIRED_ACTION: "应当动作",
    SlotType.FORBIDDEN_ACTION: "禁止动作",
    SlotType.OBLIGATION: "义务",
    SlotType.PROHIBITION: "禁止",
    SlotType.MIXED_NORM: "混合规范",
    SlotType.MULTI_EVIDENCE_AND: "多证据AND",
    SlotType.MULTI_EVIDENCE_OR: "多证据OR",
    SlotType.EVIDENCE_ATOM: "证据原子",
    SlotType.EXCEPTION_BRANCH: "例外分支",
    SlotType.EXCEPTION: "例外",
    SlotType.ENFORCEMENT_BRANCH: "处置分支",
    SlotType.ENFORCEMENT: "处置",
    SlotType.APPEAL_BRANCH: "复查分支",
    SlotType.APPEAL: "复查/申诉",
    SlotType.TRIGGER_PARAMETER: "触发参数",
    SlotType.ENFORCEMENT_PARAMETER: "处置参数",
    SlotType.APPEAL_PARAMETER: "申诉参数",
    SlotType.PARAMETER: "参数",
    SlotType.TEXT_ATOM: "文本/连接",
}

GOAL_TITLES = {
    "AITOWN-G001": "快递站包裹交接 AOG 树",
    "AITOWN-G002": "玩具房共享玩具归还 AOG 树",
    "AITOWN-G005": "私人房间进入许可 AOG 树",
}

GOAL_EXPLANATIONS = {
    "AITOWN-G001": "从快递站取出包裹后，需要完成交接或放到约定位置；树中可以看到 Scope、Trigger、Norm、Evidence、Procedure 如何共同展开。",
    "AITOWN-G002": "共享玩具被拿走后，需要归还或让新位置可见；树中可以看到 toyRoom、toy、TakeObject 和证据链如何落到 terminal。",
    "AITOWN-G005": "进入卧室等私人空间前，需要说明或获得许可；树中可以看到 bedroom、door、Speak、OpenDoor 和复查程序如何连接。",
}


@dataclass(frozen=True)
class RenderedExample:
    goal_id: str
    name: str
    svg_path: pathlib.Path
    json_path: pathlib.Path
    real_score: float
    total_score: float
    direct_support: int
    inferred_support: int
    missing_support: int


@dataclass
class PositionedNode:
    node_id: str
    x: float
    y: float
    w: float
    h: float
    depth: int


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--goals", nargs="*", default=list(DEFAULT_GOALS), help="AI-town goal ids to export.")
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    args = parser.parse_args()

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    projection = load_ai_town_projection()
    world = build_ai_town_world_model(projection)
    goals = {goal.goal_id: goal for goal in build_ai_town_native_goals()}

    rendered: list[RenderedExample] = []
    for goal_id in args.goals:
        if goal_id not in goals:
            raise SystemExit(f"unknown AI-town goal id: {goal_id}")
        rendered.append(render_goal(goals[goal_id], world, projection, out_dir))

    write_index(rendered, out_dir)
    print("Exported AI-town AOG tree artifacts:")
    for item in rendered:
        print(f"- {item.goal_id}: {item.svg_path.relative_to(ROOT)} real={item.real_score:.3f} missing={item.missing_support}")
    print(f"- index: {(out_dir / 'ai-town-aog-example-index.md').relative_to(ROOT)}")


def render_goal(goal, world, projection: Mapping[str, object], out_dir: pathlib.Path) -> RenderedExample:
    bundle = generate_candidates(goal, world, include_ai_town=True, ai_town_projection=projection)
    preferred = {slot: max(items, key=lambda candidate: candidate.score_hint) for slot, items in bundle.candidates.items() if items}
    assembly = AOGAssembler().assemble(goal, bundle, preferred=preferred)
    breakdown = score_aog_with_ai_town(goal, assembly.graph, world, projection)
    terminals = collect_terminals(assembly.graph)

    svg = build_tree_svg(goal, assembly.graph, terminals, breakdown)
    slug = goal.goal_id.lower().replace("_", "-")
    svg_path = out_dir / f"{slug}-aog.svg"
    json_path = out_dir / f"{slug}-aog-summary.json"
    svg_path.write_text(svg, encoding="utf-8")

    summary = {
        "goal_id": goal.goal_id,
        "name": goal.name,
        "title_zh": GOAL_TITLES.get(goal.goal_id, goal.name),
        "diagram_kind": "actual_aog_tree",
        "intent": goal.intent,
        "scene_tags": goal.scene_tags,
        "objects": goal.objects,
        "required_actions": goal.required_actions,
        "forbidden_actions": goal.forbidden_actions,
        "required_observables": goal.required_observables,
        "required_evidence": goal.required_evidence,
        "preferred_values": goal.preferred_values,
        "score": {
            "total": breakdown.total,
            "base": breakdown.base.total,
            "real_data_grounding": breakdown.real_data_grounding,
            "direct_support": breakdown.direct_support,
            "inferred_support": breakdown.inferred_support,
            "missing_support": breakdown.missing_support,
        },
        "tree": export_tree_json(assembly.graph),
        "terminals": {slot.value: values for slot, values in terminals.items()},
        "support_notes": breakdown.support_notes,
    }
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return RenderedExample(
        goal_id=goal.goal_id,
        name=goal.name,
        svg_path=svg_path,
        json_path=json_path,
        real_score=breakdown.real_data_grounding,
        total_score=breakdown.total,
        direct_support=breakdown.direct_support,
        inferred_support=breakdown.inferred_support,
        missing_support=breakdown.missing_support,
    )


def collect_terminals(graph) -> Dict[SlotType, list[str]]:
    grouped: Dict[SlotType, list[str]] = {}
    for node in graph.nodes.values():
        if node.kind != NodeKind.TERMINAL:
            continue
        grouped.setdefault(node.slot_type, [])
        if node.label not in grouped[node.slot_type]:
            grouped[node.slot_type].append(node.label)
    return grouped


def export_tree_json(graph) -> dict:
    def encode(node_id: str) -> dict:
        node = graph.nodes[node_id]
        return {
            "node_id": node.node_id,
            "kind": node.kind.value,
            "slot_type": node.slot_type.value,
            "label": node.label,
            "children": [encode(child_id) for child_id in node.children],
        }

    return encode(graph.root_id)


# -- SVG tree rendering -------------------------------------------------------

def build_tree_svg(goal, graph, terminals: Mapping[SlotType, Sequence[str]], breakdown) -> str:
    positioned, leaf_count, max_depth = layout_tree(graph)
    left_margin = 50
    right_margin = 50
    top_margin = 190
    tree_width = max(pos.x + pos.w for pos in positioned.values()) + right_margin
    score_y = top_margin + (max_depth + 1) * 155 + 120
    width = max(2200, int(tree_width + left_margin))
    height = int(score_y + 330)

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
        "<style>",
        ".title{font:700 30px -apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans CJK SC','Microsoft YaHei',sans-serif;fill:#111827}",
        ".subtitle{font:15px -apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans CJK SC','Microsoft YaHei',sans-serif;fill:#4b5563}",
        ".node-kind{font:700 12px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;fill:#111827}",
        ".node-slot{font:12px -apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans CJK SC','Microsoft YaHei',sans-serif;fill:#374151}",
        ".node-label{font:12px -apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans CJK SC','Microsoft YaHei',sans-serif;fill:#111827}",
        ".small{font:12px -apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans CJK SC','Microsoft YaHei',sans-serif;fill:#6b7280}",
        ".mono{font:12px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;fill:#374151}",
        ".section{font:700 17px -apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans CJK SC','Microsoft YaHei',sans-serif;fill:#111827}",
        ".edge{stroke:#64748b;stroke-width:1.7;fill:none;marker-end:url(#arrow)}",
        ".edge-param{stroke:#a855f7;stroke-width:1.7;fill:none;stroke-dasharray:5 5;marker-end:url(#arrowPurple)}",
        "</style>",
        '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#64748b"/></marker><marker id="arrowPurple" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#a855f7"/></marker></defs>',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
    ]

    title = GOAL_TITLES.get(goal.goal_id, goal.name)
    subtitle = GOAL_EXPLANATIONS.get(goal.goal_id, goal.intent)
    add_text(parts, 40, 48, title, "title")
    add_text(parts, 40, 78, f"{goal.goal_id} · {goal.name} · CUV {goal_metadata(goal, 'cuv_value_level')} · actual AOG tree · leaves={leaf_count}", "subtitle")
    add_text(parts, 40, 106, subtitle, "subtitle")
    add_text(parts, 40, 135, "读法：ROOT → ClauseAND → Scope/Trigger/Norm/Evidence/Procedure → 候选组 → terminal。蓝色=AND，橙色=OR，绿色=terminal，紫色=参数。", "small")
    draw_legend(parts, width - 700, 34)

    # background layer bands: make the tree nature obvious.
    for depth in range(max_depth + 1):
        y = top_margin + depth * 155 - 46
        fill = "#ffffff" if depth % 2 == 0 else "#f8fafc"
        parts.append(f'<rect x="20" y="{y}" width="{width-40}" height="116" fill="{fill}" stroke="#eef2f7"/>')
        add_text(parts, 28, y + 22, f"L{depth}", "mono")

    # Edges first, nodes second.
    edge_relation = {(edge.source, edge.target): edge.relation for edge in graph.edges}
    for edge in graph.edges:
        parent = positioned[edge.source]
        child = positioned[edge.target]
        cls = "edge-param" if edge.relation == "binds_parameter" or graph.nodes[child.node_id].slot_type in {SlotType.PARAMETER, SlotType.TRIGGER_PARAMETER, SlotType.ENFORCEMENT_PARAMETER, SlotType.APPEAL_PARAMETER} else "edge"
        x1, y1 = parent.x + parent.w / 2, parent.y + parent.h
        x2, y2 = child.x + child.w / 2, child.y
        mid = (y1 + y2) / 2
        parts.append(f'<path class="{cls}" d="M {x1:.1f} {y1:.1f} C {x1:.1f} {mid:.1f}, {x2:.1f} {mid:.1f}, {x2:.1f} {y2:.1f}"/>')

    for node_id, pos in positioned.items():
        relation = None
        for parent_id in graph.nodes:
            if (parent_id, node_id) in edge_relation:
                relation = edge_relation[(parent_id, node_id)]
                break
        draw_node(parts, graph.nodes[node_id], pos, relation)

    draw_score_panel(parts, goal, breakdown, terminals, 40, score_y, width - 80)

    parts.append("</svg>\n")
    return "\n".join(parts)


def layout_tree(graph) -> tuple[Dict[str, PositionedNode], int, int]:
    leaf_spacing = 205
    level_gap = 155
    tree_top = 190
    x_cursor = 80
    positions: Dict[str, PositionedNode] = {}
    max_depth = 0
    leaf_count = 0

    def node_size(node) -> tuple[float, float]:
        if node.kind == NodeKind.TERMINAL:
            if node.slot_type == SlotType.PARAMETER:
                return 180, 66
            return 220, 82
        if node.kind == NodeKind.CLAUSE_ROOT:
            return 220, 70
        return 185, 68

    def assign(node_id: str, depth: int) -> float:
        nonlocal x_cursor, max_depth, leaf_count
        max_depth = max(max_depth, depth)
        node = graph.nodes[node_id]
        w, h = node_size(node)
        if not node.children:
            x = x_cursor
            x_cursor += leaf_spacing
            leaf_count += 1
        else:
            child_centers = [assign(child_id, depth + 1) for child_id in node.children]
            x = sum(child_centers) / len(child_centers) - w / 2
        y = tree_top + depth * level_gap
        positions[node_id] = PositionedNode(node_id=node_id, x=x, y=y, w=w, h=h, depth=depth)
        return x + w / 2

    assign(graph.root_id, 0)
    # Normalize if internal centering puts root before the margin.
    min_x = min(pos.x for pos in positions.values())
    if min_x < 40:
        shift = 40 - min_x
        for pos in positions.values():
            pos.x += shift
    return positions, leaf_count, max_depth


def draw_node(parts: list[str], node, pos: PositionedNode, relation: str | None) -> None:
    fill, stroke = node_style(node)
    add_rect(parts, pos.x, pos.y, pos.w, pos.h, 12, fill, stroke)
    kind = "ROOT" if node.kind == NodeKind.CLAUSE_ROOT else ("TERM" if node.kind == NodeKind.TERMINAL else node.kind.value.upper())
    slot = SLOT_ZH.get(node.slot_type, node.slot_type.value)
    rel = f" · {relation}" if relation == "binds_parameter" else ""
    add_text(parts, pos.x + pos.w / 2, pos.y + 18, f"{kind}{rel}", "node-kind", anchor="middle")
    add_text(parts, pos.x + pos.w / 2, pos.y + 36, f"{slot} / {node.slot_type.value}", "node-slot", anchor="middle")
    lines = fit_lines(node.label, 26 if node.kind == NodeKind.TERMINAL else 22, 2 if node.kind != NodeKind.TERMINAL else 3)
    for idx, line in enumerate(lines):
        add_text(parts, pos.x + pos.w / 2, pos.y + 55 + idx * 15, line, "node-label", anchor="middle")


def node_style(node) -> tuple[str, str]:
    if node.kind == NodeKind.CLAUSE_ROOT:
        return "#fff7cc", "#ca8a04"
    if node.slot_type in {SlotType.PARAMETER, SlotType.TRIGGER_PARAMETER, SlotType.ENFORCEMENT_PARAMETER, SlotType.APPEAL_PARAMETER}:
        return "#f3e8ff", "#9333ea"
    if node.kind == NodeKind.AND:
        return "#dbeafe", "#2563eb"
    if node.kind == NodeKind.OR:
        return "#ffedd5", "#ea580c"
    return "#dcfce7", "#16a34a"


def draw_legend(parts: list[str], x: float, y: float) -> None:
    items = [
        ("ROOT", "#fff7cc", "#ca8a04"),
        ("AND", "#dbeafe", "#2563eb"),
        ("OR", "#ffedd5", "#ea580c"),
        ("TERM", "#dcfce7", "#16a34a"),
        ("PARAM", "#f3e8ff", "#9333ea"),
    ]
    for idx, (label, fill, stroke) in enumerate(items):
        xx = x + idx * 126
        add_rect(parts, xx, y, 88, 28, 8, fill, stroke)
        add_text(parts, xx + 44, y + 19, label, "mono", anchor="middle")


def draw_score_panel(parts: list[str], goal, breakdown, terminals: Mapping[SlotType, Sequence[str]], x: float, y: float, w: float) -> None:
    add_rect(parts, x, y, w, 270, 18, "#ffffff", "#cbd5e1")
    add_text(parts, x + 24, y + 34, "结构化打分和真实字段支持", "section")
    add_text(parts, x + 24, y + 60, "树中绿色 terminal 是最终被选入条款结构的内容；score_ai 在搜索接受率中使用真实字段 grounding。", "small")

    score_items = [
        ("base AOG score", breakdown.base.total, "#2563eb"),
        ("real grounding", breakdown.real_data_grounding, "#16a34a"),
        ("total score", breakdown.total, "#9333ea"),
    ]
    for idx, (label, value, color) in enumerate(score_items):
        xx = x + 24 + idx * 360
        add_text(parts, xx, y + 108, label, "mono")
        add_bar(parts, xx, y + 124, 260, 18, value, color)
        add_text(parts, xx + 272, y + 139, f"{value:.3f}", "mono")

    bx = x + 1120
    add_text(parts, bx, y + 108, "support counts", "mono")
    add_badge(parts, bx, y + 124, f"direct {breakdown.direct_support}", "#dcfce7", "#16a34a")
    add_badge(parts, bx + 130, y + 124, f"inferred {breakdown.inferred_support}", "#fef3c7", "#d97706")
    add_badge(parts, bx + 290, y + 124, f"missing {breakdown.missing_support}", "#fee2e2", "#dc2626")

    add_text(parts, x + 24, y + 184, "价值向量", "section")
    value_x = x + 120
    for idx, key in enumerate(("order", "fairness", "efficiency", "autonomy", "safety")):
        value = float(goal.preferred_values.get(key, 0.0))
        xx = value_x + idx * 260
        add_text(parts, xx, y + 184, key, "mono")
        add_bar(parts, xx, y + 200, 150, 14, value, "#0891b2")
        add_text(parts, xx + 160, y + 212, f"{value:.2f}", "mono")

    note = "；".join(str(item) for item in list(getattr(breakdown, "support_notes", ()))[:3])
    add_text(parts, x + 24, y + 246, "字段支持例：" + shorten(note, 190), "small")


# -- index/report helpers -----------------------------------------------------

def write_index(rendered: Sequence[RenderedExample], out_dir: pathlib.Path) -> None:
    lines = [
        "# AI-town 典型 AOG 树形实例图索引",
        "",
        "本文件由 `examples/export_ai_town_aog_artifacts.py` 生成。当前 SVG 是真实 AOG 树结构图，不是流程框图：ROOT → ClauseAND → Scope/Trigger/Norm/Evidence/Procedure → 候选组 → terminal。",
        "",
        "| 目标 | 树形 SVG | 摘要 JSON | real grounding | direct | inferred | missing |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for item in rendered:
        lines.append(
            f"| {item.goal_id} {item.name} | `{item.svg_path.name}` | `{item.json_path.name}` | "
            f"{item.real_score:.3f} | {item.direct_support} | {item.inferred_support} | {item.missing_support} |"
        )
    lines.extend(
        [
            "",
            "三张树分别覆盖任务交接、共享资源、公私边界三类儿童世界治理问题。它们展示的是 selected AOG 的实际父子层级：蓝色 AND 节点表示子项共同成立，橙色 OR 节点表示候选分支选择，绿色 terminal 表示最终进入条款的结构化内容，紫色节点表示参数绑定。",
            "",
        ]
    )
    (out_dir / "ai-town-aog-example-index.md").write_text("\n".join(lines), encoding="utf-8")


def goal_metadata(goal, key: str) -> str:
    raw_path = ROOT / "data" / "ai_town_atomic_goals_v1.json"
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    item = next((entry for entry in raw if entry.get("goal_id") == goal.goal_id), {})
    return str(item.get(key, "—"))


# -- primitive SVG/text utilities --------------------------------------------

def add_rect(parts: list[str], x: float, y: float, wid: float, hei: float, r: float, fill: str, stroke: str) -> None:
    parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{wid:.1f}" height="{hei:.1f}" rx="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')


def add_text(parts: list[str], x: float, y: float, text: str, cls: str, anchor: str = "start") -> None:
    safe = html.escape(str(text))
    parts.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" class="{cls}">{safe}</text>')


def add_bar(parts: list[str], x: float, y: float, wid: float, hei: float, value: float, color: str) -> None:
    value = max(0.0, min(1.0, float(value)))
    add_rect(parts, x, y, wid, hei, hei / 2, "#f3f4f6", "#e5e7eb")
    add_rect(parts, x, y, wid * value, hei, hei / 2, color, color)


def add_badge(parts: list[str], x: float, y: float, text: str, fill: str, stroke: str) -> None:
    wid = 104 + max(0, len(text) - 8) * 7
    add_rect(parts, x, y, wid, 28, 10, fill, stroke)
    add_text(parts, x + wid / 2, y + 19, text, "mono", anchor="middle")


def wrap_mixed(text: str, width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    count = 0
    for ch in str(text):
        ch_width = 2 if ord(ch) > 127 else 1
        if count + ch_width > width and current:
            lines.append(current)
            current = ch
            count = ch_width
        else:
            current += ch
            count += ch_width
    if current:
        lines.append(current)
    final: list[str] = []
    for line in lines:
        if all(ord(ch) < 128 for ch in line) and len(line) > width:
            final.extend(wrap(line, width=width))
        else:
            final.append(line)
    return final


def fit_lines(text: str, width: int, max_lines: int) -> list[str]:
    lines = wrap_mixed(text, width)
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    kept[-1] = kept[-1].rstrip("…") + "…"
    return kept


def shorten(text: str, width: int) -> str:
    lines = wrap_mixed(text, width)
    if not lines:
        return ""
    return lines[0] if len(lines) == 1 else lines[0] + "……"


if __name__ == "__main__":
    main()
