"""Single-file zero-dependency web server for the TongWorld charter demo.

Uses only the Python standard library. Wraps the existing pipeline:
  generate_candidates -> AOGAssembler -> AOGSearch -> mock LLM render
and exposes:
  GET  /              -> index.html
  GET  /app.js        -> app.js
  GET  /style.css     -> style.css
  GET  /api/goals     -> list of seed goals
  GET  /api/run?goal=TWG-001&steps=20 -> full pipeline JSON

Start:
    cd tongworld_charter_harness
    python3 web/server.py
    open http://localhost:8000
"""
from __future__ import annotations

import json
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Tuple
from urllib.parse import parse_qs, urlparse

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


WEB_DIR = pathlib.Path(__file__).resolve().parent


# ---- pipeline -> JSON --------------------------------------------------------

def goal_to_dict(goal: AtomicGoal) -> Dict[str, Any]:
    return {
        "goal_id": goal.goal_id,
        "name": goal.name,
        "category": goal.category,
        "intent": goal.intent,
        "organization_type": goal.organization_type,
        "scene_tags": list(goal.scene_tags),
        "roles": list(goal.roles),
        "objects": list(goal.objects),
        "preferred_values": dict(goal.preferred_values),
        "required_actions": list(goal.required_actions),
        "forbidden_actions": list(goal.forbidden_actions),
        "required_observables": list(goal.required_observables),
        "required_evidence": list(goal.required_evidence),
    }


def breakdown_to_dict(b: AOGScoreBreakdown) -> Dict[str, Any]:
    return {
        "total": b.total,
        "goal_alignment": b.goal_alignment,
        "world_grounding": b.world_grounding,
        "executability": b.executability,
        "procedural": b.procedural,
        "value_alignment": b.value_alignment,
        "compatibility": b.compatibility,
        "hard_constraints_ok": b.hard_constraints_ok,
        "violations": list(b.violations),
    }


def graph_to_dict(graph) -> Dict[str, Any]:
    nodes = []
    for node in graph.nodes.values():
        nodes.append({
            "id": node.node_id,
            "kind": node.kind.value,
            "slot_type": node.slot_type.value,
            "label": node.label,
            "selection_mode": node.selection_mode.value if node.selection_mode else None,
        })
    edges = [
        {"source": e.source, "target": e.target, "relation": e.relation}
        for e in graph.edges
    ]
    return {
        "root_id": graph.root_id,
        "nodes": nodes,
        "edges": edges,
        "parameters": dict(graph.parameters),
    }


def collect_payloads(graph, slot_type: SlotType) -> List[str]:
    return [n.label for n in graph.nodes.values()
            if n.slot_type == slot_type and n.kind == NodeKind.TERMINAL]


def mock_llm_render(goal: AtomicGoal, graph) -> str:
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
    paragraphs.append(f"《{goal.category}章程 · 第 {goal.goal_id} 条》")
    paragraphs.append(
        f"凡在 {scene_str} 中担任 {role_str} 之成员，于 {trigger_str} 时，应当遵循本条之规约。"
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


# ---- 自然语言叙述生成 --------------------------------------------------------
# 这些函数把结构化数据「翻译」成口语化中文，方便前端不接 LLM 也能讲清楚 AOG 和 MCMC。

# slot_type → 子树的中文名 + 「这个块管什么」一句话
SUBTREE_DESC = {
    "scope":           ("适用范围",
                        "这条章程管谁、在哪里、对什么物件生效"),
    "trigger":         ("触发条件",
                        "什么时刻 / 什么事件 / 什么状态会让本条章程被「激活」"),
    "norm_body":       ("规范主体",
                        "条款被激活后，要求做什么 / 禁止做什么"),
    "evidence_policy": ("留证策略",
                        "判断有没有遵守这条章程，需要什么凭据"),
    "procedure":       ("程序条款",
                        "出问题怎么办——含例外、惩处、申诉"),
}

# 业务名词 → 大白话；用于把英文 payload 写成普通话
TERM_ZH = {
    # 角色
    "waiter": "侍者", "cook": "厨人", "duty_manager": "值班主管",
    "farmer": "农人", "patrol_member": "巡守", "courier": "递送人",
    "shop_clerk": "掌柜", "organization_member": "组织成员",
    # 场景
    "restaurant": "酒肆", "farm": "田庄", "territory_border": "疆界",
    "shop": "商铺", "public_square": "广场",
    # 物件
    "shift": "当值班次", "checkin_record": "签到记录", "checkout_record": "签退记录",
    "fenced_land": "围栏地", "crop": "作物", "owner_tag": "物主标识",
    "delivery_task": "递送任务", "contract_record": "契约记录", "reward": "酬劳",
    # 动作
    "CheckIn": "签到", "CheckOut": "签退", "Harvest": "采收", "Deliver": "递送",
    # 证据
    "shift_schedule": "排班表", "checkin_log": "签到日志", "checkout_log": "签退日志",
    "owner_log": "物主登记", "patrol_report": "巡守报告",
    "task_log": "任务日志", "contract_log": "契约日志",
    "task_status": "任务状态", "contract_status": "契约状态",
    # 价值维度
    "order": "秩序", "fairness": "公平", "efficiency": "效率",
    "autonomy": "自治", "safety": "安全",
}

def _zh(token: str) -> str:
    """英文 token → 中文（找不到就保留原样）"""
    if not token:
        return token
    return TERM_ZH.get(token, token)

def _zh_list(tokens: List[str], sep: str = "、", limit: int = 4) -> str:
    if not tokens:
        return ""
    items = [_zh(t) for t in tokens[:limit]]
    extra = "" if len(tokens) <= limit else f" 等 {len(tokens)} 项"
    return sep.join(items) + extra

# slot 名称 → 中文（用于叙述里指代某个槽位）
SLOT_ZH = {
    "scope": "适用范围", "trigger": "触发", "norm_body": "规范主体",
    "evidence_policy": "证据策略", "procedure": "程序条款",
    "role_set": "角色集", "scene_set": "场景集", "object_set": "物件集",
    "event_trigger": "事件触发", "time_trigger": "时间触发", "state_trigger": "状态触发",
    "obligation": "义务", "prohibition": "禁令", "mixed_norm": "复合规范",
    "required_action": "必为动作", "forbidden_action": "禁为动作",
    "single_evidence": "单证据", "multi_evidence_and": "多证据-且", "multi_evidence_or": "多证据-或",
    "evidence_atom": "证据原子",
    "exception_branch": "例外分支", "exception": "例外",
    "enforcement_branch": "惩处分支", "enforcement": "惩处",
    "appeal_branch": "申诉分支", "appeal": "申诉",
    "trigger_parameter": "触发参数", "enforcement_parameter": "惩处参数", "appeal_parameter": "申诉参数",
    "parameter": "参数", "text_atom": "文本原子",
    # 算子族（与 slot 同名：trigger / scope / procedure 已覆盖；下方为单独家族）
    "norm": "规范族", "evidence": "证据族",
    "seed": "初始",
}

def _slot_zh(slot: str) -> str:
    return SLOT_ZH.get(slot, slot)


def aog_narrative(goal: AtomicGoal, graph) -> Dict[str, Any]:
    """
    生成 AOG 的自然语言总括 + 5 个子树叙述。
    返回:
        {
          "summary":  "本条 AOG 读起来是…（一段白话）",
          "subtrees": [
             {"slot": "scope", "title": "适用范围",
              "desc": "这个块管……",
              "narrative": "本条管谁、在哪里、对什么"},
             ...
          ]
        }
    """
    roles = [_zh(x) for x in collect_payloads(graph, SlotType.ROLE_SET)] or [_zh(r) for r in goal.roles]
    scenes = [_zh(x) for x in collect_payloads(graph, SlotType.SCENE_SET)] or [_zh(s) for s in goal.scene_tags]
    objects = [_zh(x) for x in collect_payloads(graph, SlotType.OBJECT_SET)] or [_zh(o) for o in goal.objects]
    ev_triggers = collect_payloads(graph, SlotType.EVENT_TRIGGER)
    tm_triggers = collect_payloads(graph, SlotType.TIME_TRIGGER)
    st_triggers = collect_payloads(graph, SlotType.STATE_TRIGGER)
    triggers_all = ev_triggers + tm_triggers + st_triggers

    required = collect_payloads(graph, SlotType.REQUIRED_ACTION)
    forbidden = collect_payloads(graph, SlotType.FORBIDDEN_ACTION)
    evidence = collect_payloads(graph, SlotType.EVIDENCE_ATOM)
    exceptions = collect_payloads(graph, SlotType.EXCEPTION)
    enforcements = collect_payloads(graph, SlotType.ENFORCEMENT)
    appeals = collect_payloads(graph, SlotType.APPEAL)

    # —— 证据策略：是 AND 还是 OR ——
    has_and = any(n.slot_type == SlotType.MULTI_EVIDENCE_AND for n in graph.nodes.values())
    has_or = any(n.slot_type == SlotType.MULTI_EVIDENCE_OR for n in graph.nodes.values())
    if has_and:
        ev_policy_zh = "需要同时具备（AND）"
    elif has_or:
        ev_policy_zh = "任一即可（OR）"
    else:
        ev_policy_zh = "单一证据即可"

    role_str = "、".join(roles[:3]) or "成员"
    scene_str = "、".join(scenes[:2]) or "本世界"

    # ---- summary 总括 ----
    summary_lines: List[str] = []
    summary_lines.append(
        f"这条 AOG 表示一条 「{goal.category}」 类章程，应用在 {scene_str} 这种场景里，"
        f"对 {role_str} 这些角色生效。"
    )
    if triggers_all:
        if tm_triggers:
            tt = "时间到点（如" + _zh_list(tm_triggers, limit=1) + "）"
        elif ev_triggers:
            tt = "某个事件发生（如" + _zh_list(ev_triggers, limit=1) + "）"
        else:
            tt = "某种状态被观察到（如" + _zh_list(st_triggers, limit=1) + "）"
        summary_lines.append(f"当 {tt} 时，本条会被激活。")
    if required and forbidden:
        summary_lines.append(
            f"被激活后，要求 {_zh_list(required)}；同时禁止 {_zh_list(forbidden)}。"
        )
    elif required:
        summary_lines.append(f"被激活后，要求 {_zh_list(required)}。")
    elif forbidden:
        summary_lines.append(f"被激活后，禁止 {_zh_list(forbidden)}。")
    if evidence:
        summary_lines.append(
            f"判断是否合规，要看 {_zh_list(evidence)} 这些凭据，且策略是「{ev_policy_zh}」。"
        )
    if exceptions:
        summary_lines.append(f"遇到 {_zh_list(exceptions, limit=2)} 这些情形，可以豁免本条。")
    if enforcements:
        summary_lines.append(f"违反时的处置：{_zh_list(enforcements, limit=2)}。")
    if appeals:
        summary_lines.append(f"被罚一方还有申诉空间：{_zh_list(appeals, limit=2)}。")

    summary = "\n".join(summary_lines)

    # ---- 子树叙述 ----
    subtrees: List[Dict[str, str]] = []
    # scope
    parts: List[str] = []
    if roles:   parts.append(f"角色：{role_str}")
    if scenes:  parts.append(f"场景：{'、'.join(scenes[:3])}")
    if objects: parts.append(f"物件：{'、'.join(objects[:3])}")
    sc_title, sc_desc = SUBTREE_DESC["scope"]
    subtrees.append({
        "slot": "scope", "title": sc_title, "desc": sc_desc,
        "narrative":
            "本条只管这些「人 / 地 / 物」——" + "；".join(parts) + "。三者是合取（AND）关系，缺一不论。"
            if parts else "本条没有指定特定的人/地/物（罕见情形）。",
    })

    # trigger
    tg_parts: List[str] = []
    if ev_triggers:  tg_parts.append(f"事件类：{_zh_list(ev_triggers, limit=2)}")
    if tm_triggers:  tg_parts.append(f"时间类：{_zh_list(tm_triggers, limit=2)}")
    if st_triggers:  tg_parts.append(f"状态类：{_zh_list(st_triggers, limit=2)}")
    tg_title, tg_desc = SUBTREE_DESC["trigger"]
    if tg_parts:
        subtrees.append({
            "slot": "trigger", "title": tg_title, "desc": tg_desc,
            "narrative":
                "本条不是常常生效，要等下面这种情况出现，才会被激活：" + "；".join(tg_parts) +
                "。这些触发条件是「择一」（OR）：满足任意一种就触发。",
        })
    else:
        subtrees.append({"slot": "trigger", "title": tg_title, "desc": tg_desc,
                         "narrative": "（当前未识别到触发条件，会在 MCMC 中改写。）"})

    # norm_body
    nm_parts: List[str] = []
    if required:  nm_parts.append("必为：" + _zh_list(required))
    if forbidden: nm_parts.append("禁为：" + _zh_list(forbidden))
    nm_title, nm_desc = SUBTREE_DESC["norm_body"]
    if nm_parts:
        subtrees.append({
            "slot": "norm_body", "title": nm_title, "desc": nm_desc,
            "narrative":
                "条款被激活后，行为人应做与不应做的：" + "；".join(nm_parts) + "。",
        })
    else:
        subtrees.append({"slot": "norm_body", "title": nm_title, "desc": nm_desc,
                         "narrative": "（暂无规范主体，需进一步生成。）"})

    # evidence
    ev_title, ev_desc = SUBTREE_DESC["evidence_policy"]
    if evidence:
        subtrees.append({
            "slot": "evidence_policy", "title": ev_title, "desc": ev_desc,
            "narrative":
                f"判断遵守与否要看这些凭证：{_zh_list(evidence)}。"
                f"组合方式是「{ev_policy_zh}」——"
                + ("AND 表示要全部到位才算证据齐备，证据要求严格。" if has_and
                   else "OR 表示有任意一项即可，证据要求较宽。" if has_or
                   else "只用单一证据。"),
        })
    else:
        subtrees.append({"slot": "evidence_policy", "title": ev_title, "desc": ev_desc,
                         "narrative": "（当前无证据原子，可能影响 executability 分项。）"})

    # procedure
    pr_parts: List[str] = []
    if exceptions:    pr_parts.append("例外：" + _zh_list(exceptions, limit=2))
    if enforcements:  pr_parts.append("惩处：" + _zh_list(enforcements, limit=2))
    if appeals:       pr_parts.append("申诉：" + _zh_list(appeals, limit=2))
    pr_title, pr_desc = SUBTREE_DESC["procedure"]
    if pr_parts:
        subtrees.append({
            "slot": "procedure", "title": pr_title, "desc": pr_desc,
            "narrative":
                "出了问题怎么办，本条都备好了通道：" + "；".join(pr_parts) +
                "。三个分支是 AND 关系（都要有），但每个分支内部是 OR（具体方式择一）。",
        })
    else:
        subtrees.append({"slot": "procedure", "title": pr_title, "desc": pr_desc,
                         "narrative": "（程序条款不全，这通常意味着 procedural 分项偏低。）"})

    return {"summary": summary, "subtrees": subtrees}


# 算子的「白话 + 为什么这么做」模板
def _step_narrative(
    step_idx: int,
    cur: Dict[str, Any],
    prev: Dict[str, Any] | None,
    last_by_slot: Dict[str, str],
    score_curve: List[float],
) -> Dict[str, str]:
    """
    生成单步 trace 的白话叙述。
    cur: 当前 step 的 trace 项 (dict)
    prev: 前一步的 trace 项（用于 score 对比）
    last_by_slot: 在本步之前，每个 slot 上最后被接受的 candidate label
    """
    op = cur["operator_type"]
    family = cur["move_family"]
    slot = cur["slot_type"]
    label = cur["candidate_label"]
    score = cur["score"]
    prev_score = prev["score"] if prev else score
    delta = score - prev_score
    accepted = cur["accepted"]
    old_label = last_by_slot.get(slot)

    slot_zh = _slot_zh(slot)
    label_zh = _zh(label)

    # —— 「本步发生了什么」 ——
    if op == "seed":
        what = "搜索的起点。把每个槽位先用「分数预估最高」的候选填上，作为 MCMC 的初始解。"
    elif op == "evidence_policy_swap":
        if "and" in slot.lower() and "or" in (old_label or "").lower():
            what = "把证据策略从「任一即可（OR）」切回「全部都要（AND）」——证据要求收紧。"
        elif "or" in slot.lower() or "or" in label.lower():
            what = "把证据策略从「全部都要（AND）」改成「任一即可（OR）」——证据要求放宽。"
        else:
            what = f"在「证据策略」里换了一种组合方式：选了 {label_zh}。"
    elif op == "parameter_only_move":
        if old_label and old_label != label and ("=" in old_label or "=" in label):
            what = f"只动了一个参数：{old_label} → {label}。结构没变，只是阈值/数值变了。"
        else:
            what = f"调了一个参数：{label_zh}。结构没变。"
    elif op == "coordinated_trigger_evidence_move":
        what = (f"同时换了「触发」和「证据」一对组合：{label_zh}。"
                "单独动一边可能让两边对不上（比如时间触发但需要事件日志），所以这个算子两边一起改。")
    elif op == "replace_slot_candidate":
        if old_label and old_label != label:
            what = f"把「{slot_zh}」槽位里的「{_zh(old_label)}」换成了「{label_zh}」。"
        else:
            what = f"在「{slot_zh}」槽位里挑了一个候选：{label_zh}。"
    else:
        what = f"算子 {op}：在 {slot_zh} 上替换为 {label_zh}。"

    # —— 「为什么会试这一步」 ——
    # 算子族选择的权重在 aog_search.py 里：分项偏低就给对应族加权。
    # 这里反推：如果总分从 prev 上来已经较高，可能是探索；偏低的话是对某个分项做修补。
    family_reason = {
        "trigger":   "因为搜索器在试着调整「什么时候触发」",
        "norm":      "因为搜索器在试着调整「要求做什么 / 禁止做什么」",
        "evidence":  "因为搜索器在试着调整「需要哪些凭证、严格程度多大」",
        "procedure": "因为搜索器在试着完善「例外 / 惩处 / 申诉」流程",
        "scope":     "因为搜索器在试着扩缩「适用人/地/物」的范围",
        "seed":      "",
    }.get(family, f"算子族 {family}")
    if op == "seed":
        why = ""
    else:
        why = family_reason + "。"

    # —— 「结果如何」 ——
    if op == "seed":
        result = f"初始总分 = {score:.3f}。"
    elif accepted and delta > 0.001:
        result = f"总分从 {prev_score:.3f} 涨到 {score:.3f}（+{delta:.3f}），明显改进，被接受。"
    elif accepted and abs(delta) <= 0.001:
        result = f"总分基本没变（{score:.3f}），但被接受了——属于侧向探索。"
    elif accepted and delta < 0:
        result = (f"总分从 {prev_score:.3f} 反而降到 {score:.3f}（{delta:.3f}）。"
                  "MCMC 在低温下仍以小概率接受劣解，这是为了跳出局部最优。")
    else:
        result = f"提议得到 {score:.3f}，相对当前没有提升，被拒绝。下一步会从原状态再出发。"

    return {"what": what, "why": why, "result": result}


def search_summary_narrative(trace: List[Dict[str, Any]], best_total: float) -> str:
    """对整次 MCMC 搜索做一段「整体走向」白话叙述。"""
    if not trace:
        return ""
    accepted = [t for t in trace if t["accepted"]]
    rejected_n = len(trace) - len(accepted)
    seed_score = trace[0]["score"]

    # 找出分数明显跳变的步（accepted 且 delta > 0.02）
    jumps: List[Tuple[int, float, float, str]] = []  # (step, delta, score, op)
    prev = trace[0]["score"]
    for t in trace[1:]:
        if t["accepted"]:
            d = t["score"] - prev
            if d > 0.02:
                jumps.append((t["step"], d, t["score"], t["operator_type"]))
            prev = t["score"]

    # 算子使用频次
    op_counter: Dict[str, int] = {}
    for t in trace:
        if t["operator_type"] != "seed":
            op_counter[t["operator_type"]] = op_counter.get(t["operator_type"], 0) + 1
    op_zh = {
        "replace_slot_candidate": "替换槽位候选",
        "parameter_only_move": "只调参数",
        "evidence_policy_swap": "证据策略切换",
        "coordinated_trigger_evidence_move": "触发-证据联动",
    }
    top_ops = sorted(op_counter.items(), key=lambda kv: -kv[1])[:3]

    lines: List[str] = []
    lines.append(
        f"这次搜索一共跑了 {len(trace) - 1} 步（不含初始），"
        f"接受 {len(accepted) - 1} 次、拒绝 {rejected_n} 次，"
        f"总分从 {seed_score:.3f} 起步，最终最佳为 {best_total:.3f}。"
    )
    if jumps:
        first = jumps[0]
        lines.append(
            f"第一次明显跳升发生在 step {first[0]}：用了「{op_zh.get(first[3], first[3])}」算子，"
            f"分数 +{first[1]:.3f} 跳到 {first[2]:.3f}。"
        )
        if len(jumps) > 1:
            last_j = jumps[-1]
            lines.append(
                f"之后又有 {len(jumps) - 1} 次较大改进，最后一次是 step {last_j[0]}（"
                f"{op_zh.get(last_j[3], last_j[3])}，到 {last_j[2]:.3f}）。"
            )
    else:
        lines.append("整段搜索没有大跳变——说明初始解已经接近局部最优，MCMC 主要在做小幅度精调。")

    if top_ops:
        op_str = "、".join(f"{op_zh.get(k, k)}×{v}" for k, v in top_ops)
        lines.append(f"最常用的算子是：{op_str}。")

    if best_total >= 0.95:
        lines.append("最终分数已经接近 1.0，章程在「目标对齐 / 世界落地 / 可执行性 / 程序完备 / 价值对齐 / 内部相容」上几乎都达标。")
    elif best_total >= 0.85:
        lines.append("最终分数在合格线以上，但还有打磨空间——多跑几步或调高温度可能还能再涨。")
    else:
        lines.append("最终分数偏低，建议加大步数或检查约束是否过紧。")

    return "\n".join(lines)


def run_pipeline(goal_id: str, steps: int) -> Dict[str, Any]:
    world = build_default_world_model()
    goals = build_demo_goals()
    goal = next((g for g in goals if g.goal_id == goal_id), goals[0])

    # stage 1
    try:
        constraints = load_json("environment_constraints_v1.json")
    except FileNotFoundError:
        constraints = {}
    constraints_brief: Dict[str, str] = {}
    if isinstance(constraints, dict):
        for key, value in list(constraints.items())[:8]:
            preview = json.dumps(value, ensure_ascii=False)
            if len(preview) > 140:
                preview = preview[:137] + "..."
            constraints_brief[key] = preview

    # stage 2
    bundle = generate_candidates(goal, world)
    candidates_summary = []
    for slot_type, items in bundle.candidates.items():
        if not items:
            continue
        items_data = [
            {"label": c.label, "score_hint": c.score_hint, "source": c.source,
             "payloads": list(c.payloads)}
            for c in items
        ]
        candidates_summary.append({
            "slot": slot_type.value,
            "count": len(items),
            "items": items_data,
        })

    # stage 3
    assembler = AOGAssembler()
    preferred = {st: max(items, key=lambda c: c.score_hint)
                 for st, items in bundle.candidates.items() if items}
    initial = assembler.assemble(goal, bundle, preferred=preferred)
    initial_breakdown = score_aog(goal, initial.graph, world)

    # stage 4
    search = AOGSearch(world=world, seed=31)
    result = search.run(goal, steps=steps)
    trace_raw = [
        {
            "step": t.step,
            "move_family": t.move_family,
            "operator_type": t.operator_type,
            "slot_type": t.slot_type,
            "candidate_label": t.candidate_label,
            "score": t.score,
            "accepted": t.accepted,
        }
        for t in result.trace
    ]
    # 给每步加一段白话叙述（what / why / result）
    last_by_slot: Dict[str, str] = {}
    score_curve = [t["score"] for t in trace_raw]
    trace = []
    for i, t in enumerate(trace_raw):
        prev = trace_raw[i - 1] if i > 0 else None
        narrative = _step_narrative(i, t, prev, last_by_slot, score_curve)
        # 只有 accepted 的 step 才更新 last_by_slot（拒绝的提议没真正改）
        if t["accepted"]:
            last_by_slot[t["slot_type"]] = t["candidate_label"]
        trace.append({**t, "narrative": narrative})

    # stage 5
    rendered = mock_llm_render(goal, result.best_assembly.graph)

    # 自然语言叙述（不接 LLM 也能让人看懂）
    initial_aog_nar = aog_narrative(goal, initial.graph)
    best_aog_nar = aog_narrative(goal, result.best_assembly.graph)
    summary_nar = search_summary_narrative(trace, result.best_breakdown.total)

    return {
        "goal": goal_to_dict(goal),
        "constraints": constraints_brief,
        "candidates": candidates_summary,
        "initial_aog": graph_to_dict(initial.graph),
        "initial_breakdown": breakdown_to_dict(initial_breakdown),
        "initial_aog_narrative": initial_aog_nar,
        "best_aog_narrative": best_aog_nar,
        "search": {
            "steps": steps,
            "trace": trace,
            "best_breakdown": breakdown_to_dict(result.best_breakdown),
            "best_aog": graph_to_dict(result.best_assembly.graph),
            "summary_narrative": summary_nar,
        },
        "rendered_charter": rendered,
    }


# ---- HTTP --------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # quiet logs
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: pathlib.Path, content_type: str) -> None:
        if not path.exists():
            self.send_error(404, f"not found: {path.name}")
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            self._send_file(WEB_DIR / "index.html", "text/html; charset=utf-8")
            return
        if path == "/app.js":
            self._send_file(WEB_DIR / "app.js", "application/javascript; charset=utf-8")
            return
        if path == "/style.css":
            self._send_file(WEB_DIR / "style.css", "text/css; charset=utf-8")
            return

        if path == "/api/goals":
            goals = [goal_to_dict(g) for g in build_demo_goals()]
            self._send_json(200, {"goals": goals})
            return

        if path == "/api/run":
            params = parse_qs(parsed.query)
            goal_id = params.get("goal", ["TWG-001"])[0]
            try:
                steps = int(params.get("steps", ["20"])[0])
            except ValueError:
                steps = 20
            steps = max(1, min(steps, 200))
            try:
                payload = run_pipeline(goal_id, steps)
            except Exception as exc:  # surface to UI
                self._send_json(500, {"error": str(exc), "type": type(exc).__name__})
                return
            self._send_json(200, payload)
            return

        self.send_error(404, f"unknown path: {path}")


def _bind_server(start_port: int, max_tries: int = 20) -> ThreadingHTTPServer:
    """Try start_port, fall back to next free port if busy."""
    last_err: OSError | None = None
    for offset in range(max_tries):
        port = start_port + offset
        try:
            ThreadingHTTPServer.allow_reuse_address = True
            srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            srv.actual_port = port  # type: ignore[attr-defined]
            if offset > 0:
                print(f"[info] port {start_port} busy, falling back to {port}")
            return srv
        except OSError as e:
            last_err = e
            if e.errno not in (48, 98):  # EADDRINUSE on macOS / Linux
                raise
            continue
    raise SystemExit(
        f"could not find free port in {start_port}..{start_port + max_tries - 1}: {last_err}"
    )


def main() -> None:
    start_port = 8000
    if len(sys.argv) > 1:
        try:
            start_port = int(sys.argv[1])
        except ValueError:
            pass
    server = _bind_server(start_port)
    port = getattr(server, "actual_port", start_port)
    print(f"TongWorld charter demo: http://127.0.0.1:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
