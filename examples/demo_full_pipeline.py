"""Animated end-to-end demo for the TongWorld charter pipeline.

Runs the full flow on one representative atomic goal, narrating each stage
with terminal output paced for live viewing or screen recording:

  1. load atomic goal + environment constraints
  2. generate slot candidates
  3. assemble initial AOG (with structural sketch)
  4. MCMC search with live score curve
  5. mock LLM rendering of the final natural-language charter clause

Run:
    python3 examples/demo_full_pipeline.py
    python3 examples/demo_full_pipeline.py --fast      # less sleep
    python3 examples/demo_full_pipeline.py --no-sleep  # zero sleep
    python3 examples/demo_full_pipeline.py --goal TWG-001
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
from typing import Dict, List, Tuple

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tongworld_charter.aog_assembly import AOGAssembler
from tongworld_charter.aog_scoring import AOGScoreBreakdown, score_aog
from tongworld_charter.aog_search import AOGSearch
from tongworld_charter.candidate_generators import generate_candidates
from tongworld_charter.charter_aog import NodeKind, SlotType
from tongworld_charter.data_loader import load_json
from tongworld_charter.representations import AtomicGoal
from tongworld_charter.world_model import build_default_world_model, build_demo_goals


# -- terminal helpers ----------------------------------------------------------

class Pacer:
    def __init__(self, multiplier: float) -> None:
        self.multiplier = multiplier

    def sleep(self, seconds: float) -> None:
        if self.multiplier <= 0:
            return
        time.sleep(seconds * self.multiplier)


C_RESET = "\033[0m"
C_DIM = "\033[2m"
C_BOLD = "\033[1m"
C_CYAN = "\033[36m"
C_GREEN = "\033[32m"
C_YELLOW = "\033[33m"
C_RED = "\033[31m"
C_MAGENTA = "\033[35m"
C_BLUE = "\033[34m"


def color(text: str, code: str) -> str:
    return f"{code}{text}{C_RESET}"


def banner(title: str, pacer: Pacer) -> None:
    bar = "═" * 72
    print()
    print(color(bar, C_CYAN))
    print(color(f"  {title}", C_BOLD + C_CYAN))
    print(color(bar, C_CYAN))
    pacer.sleep(0.4)


def step_header(idx: int, total: int, label: str, pacer: Pacer) -> None:
    print()
    print(color(f"[{idx}/{total}] {label}", C_BOLD + C_YELLOW))
    print(color("─" * 72, C_DIM))
    pacer.sleep(0.25)


def typewriter(text: str, pacer: Pacer, per_char: float = 0.004) -> None:
    if pacer.multiplier <= 0:
        print(text)
        return
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(per_char * pacer.multiplier)
    sys.stdout.write("\n")


def progress_bar(value: float, width: int = 24, lo: float = 0.0, hi: float = 1.0) -> str:
    span = hi - lo if hi > lo else 1.0
    frac = max(0.0, min(1.0, (value - lo) / span))
    filled = int(round(frac * width))
    return "█" * filled + "·" * (width - filled)


# -- stage 1: inputs -----------------------------------------------------------

def pick_goal(goals: Tuple[AtomicGoal, ...], goal_id: str | None) -> AtomicGoal:
    if goal_id:
        for goal in goals:
            if goal.goal_id == goal_id:
                return goal
        raise SystemExit(f"goal {goal_id} not found in seed_goals.json")
    return goals[0]


def show_inputs(goal: AtomicGoal, pacer: Pacer) -> None:
    step_header(1, 5, "加载原子目标 + 环境约束", pacer)
    print(color("原子目标", C_BOLD))
    print(f"  goal_id      : {color(goal.goal_id, C_GREEN)}")
    print(f"  name         : {goal.name}")
    print(f"  category     : {goal.category}")
    print(f"  organization : {goal.organization_type}")
    print(f"  scenes       : {', '.join(goal.scene_tags)}")
    print(f"  roles        : {', '.join(goal.roles)}")
    print(f"  intent       : {color(goal.intent, C_DIM)}")
    print(f"  required_act : {', '.join(goal.required_actions) or '—'}")
    print(f"  forbidden_act: {', '.join(goal.forbidden_actions) or '—'}")
    pacer.sleep(0.5)

    print()
    print(color("preferred_values 价值偏好", C_BOLD))
    for dim, val in goal.preferred_values.items():
        bar = progress_bar(val, width=20)
        print(f"  {dim:<10} {color(bar, C_BLUE)} {val:.2f}")
        pacer.sleep(0.05)
    pacer.sleep(0.3)

    print()
    print(color("环境约束 (environment_constraints_v1.json)", C_BOLD))
    try:
        constraints = load_json("environment_constraints_v1.json")
    except FileNotFoundError:
        constraints = {}
    if isinstance(constraints, dict):
        keys = list(constraints.keys())[:6]
        for key in keys:
            value = constraints[key]
            preview = json.dumps(value, ensure_ascii=False)
            if len(preview) > 60:
                preview = preview[:57] + "..."
            print(f"  · {key}: {color(preview, C_DIM)}")
            pacer.sleep(0.05)
    pacer.sleep(0.4)


# -- stage 2: candidates -------------------------------------------------------

def show_candidates(goal: AtomicGoal, world, pacer: Pacer):
    step_header(2, 5, "生成 slot 候选 (candidate generators)", pacer)
    bundle = generate_candidates(goal, world)
    slot_summary: List[Tuple[str, int, str]] = []
    total = 0
    for slot_type, items in bundle.candidates.items():
        if not items:
            continue
        total += len(items)
        best = max(items, key=lambda c: c.score_hint)
        slot_summary.append((slot_type.value, len(items), best.label))

    print(f"共 {color(str(len(slot_summary)), C_GREEN)} 个非空 slot, "
          f"{color(str(total), C_GREEN)} 个候选条目")
    print()
    print(f"  {'slot':<24} {'#':>3}   best-by-hint")
    print(color("  " + "─" * 70, C_DIM))
    for name, count, best_label in slot_summary[:14]:
        truncated = best_label if len(best_label) <= 38 else best_label[:35] + "..."
        print(f"  {name:<24} {count:>3}   {color(truncated, C_MAGENTA)}")
        pacer.sleep(0.05)
    if len(slot_summary) > 14:
        print(color(f"  ... 还有 {len(slot_summary) - 14} 个 slot", C_DIM))
    pacer.sleep(0.5)
    return bundle


# -- stage 3: assemble ---------------------------------------------------------

def show_assembly(goal: AtomicGoal, bundle, world, pacer: Pacer):
    step_header(3, 5, "装配初始 AOG (Charter AOG skeleton)", pacer)
    assembler = AOGAssembler()
    preferred = {st: max(items, key=lambda c: c.score_hint)
                 for st, items in bundle.candidates.items() if items}
    assembly = assembler.assemble(goal, bundle, preferred=preferred)
    breakdown = score_aog(goal, assembly.graph, world)

    graph = assembly.graph
    n_nodes = len(graph.nodes)
    n_edges = len(graph.edges)
    n_terminals = sum(1 for n in graph.nodes.values() if n.kind == NodeKind.TERMINAL)
    n_and = sum(1 for n in graph.nodes.values() if n.kind == NodeKind.AND)
    n_or = sum(1 for n in graph.nodes.values() if n.kind == NodeKind.OR)
    print(f"AOG 结构: {color(str(n_nodes), C_GREEN)} 节点, "
          f"{color(str(n_edges), C_GREEN)} 边  "
          f"(AND={n_and}, OR={n_or}, terminal={n_terminals})")
    pacer.sleep(0.3)

    print()
    print(color("结构摘要 (顶层 → terminal)", C_BOLD))
    sketch = build_aog_sketch(graph)
    for line in sketch:
        print(line)
        pacer.sleep(0.04)
    pacer.sleep(0.4)

    print()
    print(color("初始打分", C_BOLD))
    render_breakdown(breakdown, label="初始", pacer=pacer)
    return assembly, breakdown


def build_aog_sketch(graph) -> List[str]:
    children: Dict[str, List[str]] = {}
    for edge in graph.edges:
        children.setdefault(edge.source, []).append(edge.target)
    lines: List[str] = []

    def walk(node_id: str, prefix: str, is_last: bool, depth: int) -> None:
        if depth > 3:
            return
        node = graph.nodes[node_id]
        connector = "└─ " if is_last else "├─ "
        kind_tag = node.kind.value
        if node.kind == NodeKind.TERMINAL:
            label = color(node.label, C_GREEN)
        elif node.kind == NodeKind.AND:
            label = color(node.label, C_CYAN)
        elif node.kind == NodeKind.OR:
            label = color(node.label, C_YELLOW)
        else:
            label = color(node.label, C_BOLD)
        slot = color(f"[{node.slot_type.value}]", C_DIM)
        lines.append(f"  {prefix}{connector}{label} {slot} {color('('+kind_tag+')', C_DIM)}")
        kids = children.get(node_id, [])
        kids = kids[:5]
        for i, kid in enumerate(kids):
            last = i == len(kids) - 1
            extension = "   " if is_last else "│  "
            walk(kid, prefix + extension, last, depth + 1)

    walk(graph.root_id, "", True, 0)
    return lines


# -- stage 4: search -----------------------------------------------------------

def show_search(goal: AtomicGoal, world, pacer: Pacer, steps: int):
    step_header(4, 5, "MCMC 搜索 (Metropolis-Hastings on AOG)", pacer)
    search = AOGSearch(world=world, seed=31)
    result = search.run(goal, steps=steps)

    print(f"运行 {color(str(steps), C_GREEN)} 步, "
          f"接受 {color(str(sum(1 for s in result.trace if s.accepted)), C_GREEN)} 步, "
          f"拒绝 {color(str(sum(1 for s in result.trace if not s.accepted)), C_RED)} 步")
    pacer.sleep(0.3)

    print()
    print(color("搜索轨迹 (live, 显示 score 变化)", C_BOLD))
    print(f"  {'step':>4} {'family':<10} {'op':<28} {'score':>6}  result")
    print(color("  " + "─" * 70, C_DIM))

    best_so_far = -1.0
    for trace in result.trace:
        accepted_mark = color("✓ 接受", C_GREEN) if trace.accepted else color("✗ 拒绝", C_RED)
        is_new_best = trace.accepted and trace.score > best_so_far
        if is_new_best:
            best_so_far = trace.score
            tail = color("  ★ NEW BEST", C_BOLD + C_MAGENTA)
        else:
            tail = ""
        op_short = trace.operator_type.replace("_", " ")[:26]
        print(f"  {trace.step:>4} {trace.move_family:<10} {op_short:<28} "
              f"{trace.score:>6.3f}  {accepted_mark}{tail}")
        pacer.sleep(0.06)

    pacer.sleep(0.4)
    print()
    print(color("分数演化曲线", C_BOLD))
    render_score_curve(result.trace, pacer)

    pacer.sleep(0.3)
    print()
    print(color("搜索完成. 最佳 AOG 打分:", C_BOLD))
    render_breakdown(result.best_breakdown, label="最佳", pacer=pacer)
    return result


def render_score_curve(trace, pacer: Pacer) -> None:
    scores = [t.score for t in trace]
    if not scores:
        return
    lo = min(scores)
    hi = max(scores)
    span = max(hi - lo, 1e-3)
    rows = 8
    cols = min(len(scores), 60)
    if len(scores) > cols:
        stride = len(scores) / cols
        sampled = [scores[int(i * stride)] for i in range(cols)]
    else:
        sampled = scores
    grid = [[" "] * len(sampled) for _ in range(rows)]
    for x, s in enumerate(sampled):
        norm = (s - lo) / span
        y = rows - 1 - int(round(norm * (rows - 1)))
        for yy in range(y, rows):
            grid[yy][x] = "▇" if yy == y else "│"
    for row_idx, row in enumerate(grid):
        marker = ""
        if row_idx == 0:
            marker = f" {hi:.3f}"
        elif row_idx == rows - 1:
            marker = f" {lo:.3f}"
        print("  " + color("".join(row), C_BLUE) + color(marker, C_DIM))
        pacer.sleep(0.04)


def render_breakdown(b: AOGScoreBreakdown, label: str, pacer: Pacer) -> None:
    rows = [
        ("total          ", b.total, C_BOLD + C_GREEN),
        ("goal_alignment ", b.goal_alignment, C_GREEN),
        ("world_grounding", b.world_grounding, C_GREEN),
        ("executability ", b.executability, C_GREEN),
        ("procedural    ", b.procedural, C_GREEN),
        ("value_alignment", b.value_alignment, C_GREEN),
        ("compatibility ", b.compatibility, C_GREEN),
    ]
    for name, val, c in rows:
        bar = progress_bar(val, width=24)
        print(f"  {name} {color(bar, c)} {val:.3f}")
        pacer.sleep(0.04)
    hard = color("✓ 通过", C_GREEN) if b.hard_constraints_ok else color("✗ 违规", C_RED)
    print(f"  hard_constraint {hard}")
    if b.violations:
        for v in b.violations[:3]:
            print(color(f"    · {v}", C_RED))
    pacer.sleep(0.3)


# -- stage 5: mock LLM rendering ----------------------------------------------

NODE_KIND = NodeKind  # alias

def collect_payloads(graph, slot_type: SlotType) -> List[str]:
    return [n.label for n in graph.nodes.values()
            if n.slot_type == slot_type and n.kind == NODE_KIND.TERMINAL]


def mock_llm_render(goal: AtomicGoal, graph) -> str:
    """Template-based renderer that mimics what an LLM would produce.

    Reads terminals from the searched AOG and fills a Chinese clause template.
    Not a real LLM call — placeholder for the future Claude API renderer.
    """
    roles = collect_payloads(graph, SlotType.ROLE_SET) or list(goal.roles)
    scenes = collect_payloads(graph, SlotType.SCENE_SET) or list(goal.scene_tags)
    triggers = (collect_payloads(graph, SlotType.EVENT_TRIGGER)
                + collect_payloads(graph, SlotType.TIME_TRIGGER)
                + collect_payloads(graph, SlotType.STATE_TRIGGER))
    required = collect_payloads(graph, SlotType.REQUIRED_ACTION)
    forbidden = collect_payloads(graph, SlotType.FORBIDDEN_ACTION)
    evidence = collect_payloads(graph, SlotType.EVIDENCE_ATOM)
    exception = collect_payloads(graph, SlotType.EXCEPTION)
    enforcement = collect_payloads(graph, SlotType.ENFORCEMENT)
    appeal = collect_payloads(graph, SlotType.APPEAL)

    role_str = "、".join(roles[:3]) if roles else "成员"
    scene_str = "、".join(scenes[:2]) if scenes else "通世界"
    trigger_str = "或".join(triggers[:2]) if triggers else "履职过程中"
    paragraphs: List[str] = []
    paragraphs.append(
        f"《{goal.category}章程 · 第 {goal.goal_id} 条》"
    )
    paragraphs.append(
        f"凡在 {scene_str} 中担任 {role_str} 之成员，"
        f"于 {trigger_str} 时，应当遵循本条之规约。"
    )
    if required:
        paragraphs.append("一、必为之事：" + "；".join(required[:3]) + "。")
    if forbidden:
        paragraphs.append("二、禁为之事：" + "；".join(forbidden[:3]) + "。")
    if evidence:
        paragraphs.append("三、留证之事：相关行为应以 " + "、".join(evidence[:3]) + " 为凭。")
    if exception:
        paragraphs.append("四、例外之事：若 " + "；又或 ".join(exception[:2]) + "，可暂免本条之责。")
    if enforcement:
        paragraphs.append("五、违章之罚：" + "；".join(enforcement[:2]) + "。")
    if appeal:
        paragraphs.append("六、申诉之路：受罚者可 " + "；亦可 ".join(appeal[:2]) + "。")
    return "\n".join(paragraphs)


def show_render(goal: AtomicGoal, search_result, pacer: Pacer) -> None:
    step_header(5, 5, "LLM 渲染自然语言章程 (mock)", pacer)
    print(color("注: 当前为占位 mock renderer, 真接 Claude API 时替换 mock_llm_render() 即可。", C_DIM))
    pacer.sleep(0.3)
    print()
    print(color("Prompt 草稿 (将发送给 LLM)", C_BOLD))
    prompt_preview = (
        f"system: 你是世界设定中的制度起草专家，请把下列结构化条款渲染为古朴中文。\n"
        f"user:\n  goal: {goal.goal_id} {goal.name}\n"
        f"  category: {goal.category}\n  AOG 节点摘要: ... (terminals)"
    )
    for line in prompt_preview.splitlines():
        print(color("  " + line, C_DIM))
        pacer.sleep(0.04)

    pacer.sleep(0.4)
    print()
    print(color("LLM 输出 (流式):", C_BOLD + C_MAGENTA))
    print(color("─" * 72, C_DIM))
    rendered = mock_llm_render(goal, search_result.best_assembly.graph)
    typewriter(rendered, pacer, per_char=0.005)
    print(color("─" * 72, C_DIM))
    pacer.sleep(0.4)


# -- main ----------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--goal", default=None,
                   help="goal_id from seed_goals.json (default: first one)")
    p.add_argument("--steps", type=int, default=20,
                   help="MCMC steps (default 20 for demo pacing)")
    p.add_argument("--fast", action="store_true",
                   help="run with reduced sleep (0.3x)")
    p.add_argument("--no-sleep", action="store_true",
                   help="disable all sleep — instant output")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    if args.no_sleep:
        pacer = Pacer(0.0)
    elif args.fast:
        pacer = Pacer(0.3)
    else:
        pacer = Pacer(1.0)

    banner("TongWorld 章程生成 · 端到端 Demo", pacer)
    typewriter(
        "演示流程: 原子目标 → 候选生成 → AOG 装配 → 打分 → MCMC 搜索 → 自然语言章程",
        pacer, per_char=0.006,
    )

    world = build_default_world_model()
    goals = build_demo_goals()
    goal = pick_goal(goals, args.goal)

    show_inputs(goal, pacer)
    bundle = show_candidates(goal, world, pacer)
    show_assembly(goal, bundle, world, pacer)
    search_result = show_search(goal, world, pacer, steps=args.steps)
    show_render(goal, search_result, pacer)

    banner("Demo 完成", pacer)
    print(color("提示:", C_BOLD)
          + "  --fast 加速  |  --no-sleep 一次性打印  |  --goal TWG-002 切换目标")
    print()


if __name__ == "__main__":
    main()
