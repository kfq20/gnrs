# 原子管理目标兼容映射表

## 目的

本文档说明：第一阶段 canonical 原子管理目标结构，如何映射到当前运行时 `AtomicGoal` 结构。

当前策略是：

- 先提高上游目标库的表达能力
- 同时保持运行时兼容
- 后续是否迁移运行时，再单独决定

## 映射表

| canonical 字段 | 当前 `AtomicGoal` 字段 | 状态 | 说明 |
| --- | --- | --- | --- |
| `goal_id` | `goal_id` | 直接映射 | 无变化 |
| `name` | `name` | 直接映射 | 无变化 |
| `category` | `category` | 直接映射 | 当前阶段应保持运行时兼容类别 |
| `intent` | `intent` | 直接映射 | 无变化 |
| `organization_type` | `organization_type` | 直接映射 | 无变化 |
| `scene_tags` | `scene_tags` | 直接映射 | 尽量使用当前 world model 中支持的场景词汇 |
| `roles` | `roles` | 直接映射 | 尽量使用当前 world model 中支持的角色词汇 |
| `objects` | `objects` | 直接映射 | 无变化 |
| `preferred_values` | `preferred_values` | 直接映射 | 保留当前五维工程向量 |
| `required_actions` | `required_actions` | 直接映射 | 两边都可选 |
| `forbidden_actions` | `forbidden_actions` | 直接映射 | 两边都可选 |
| `required_observables` | `required_observables` | 直接映射 | 两边都可选 |
| `required_evidence` | `required_evidence` | 直接映射 | 两边都可选 |
| `scene_family` | 无 | 扩展字段 | 当前只保留在 canonical 层 |
| `cuv_value_level` | 无 | 扩展字段 | 当前只保留在 canonical 层，表示理论上的主要价值驱动层 |
| `cuv_value_reason` | 无 | 扩展字段 | 当前只保留在 canonical 层 |
| `cuv_secondary_levels` | 无 | 扩展字段 | 当前只保留在 canonical 层 |
| `protagonist_anchor` | 无 | 扩展字段 | 当前只保留在 canonical 层 |
| `situation` | 无 | 扩展字段 | 当前只保留在 canonical 层 |
| `risk_or_tension` | 无 | 扩展字段 | 当前只保留在 canonical 层 |
| `charter_target` | 无 | 扩展字段 | 当前只保留在 canonical 层 |
| `world_plausibility_note` | 无 | 扩展字段 | 当前只保留在 canonical 层 |
| `projection_hint` | 无 | 文档辅助字段 | 仅作投影说明 |

补充说明：

- `preferred_values` 依然是当前运行时字段
- 但它应理解为用于评分 / 搜索的工程投影
- 它并不等于完整的 CUV `V` 空间

## 投影规则

### 规则 1：运行时核心字段原样保留

凡是当前 `AtomicGoal` 已经定义的字段，都优先直接映射，不做不必要改写。

### 规则 2：规范扩展字段暂留在 canonical 层

第一阶段新增的场景分类、CUV 驱动、情境、张力、章程指向等信息，暂不要求进入运行时数据结构。

### 规则 3：`scene_family` 是本体层，`category` 是兼容层

当前运行时依赖 `category`，
而 canonical 层真正的一阶分类轴是 `scene_family`。

因此：
- 第一阶段保持 `category` 稳定
- 同时把 `scene_family` 作为更丰富的上位结构显式写出来

### 规则 4：CUV 字段目前属于规范层信息

`cuv_value_level / cuv_value_reason / cuv_secondary_levels` 在当前阶段主要服务于：

- 理论解释
- 样例分析
- 后续目标生成与评分扩展

而不是当前运行时直接消费的字段。

### 规则 5：第一阶段样例尽量使用当前运行时词汇表

为了保持安全投影，第一阶段样例应优先使用当前 `world_model.json` 中已有词汇：

- 场景
- 角色
- 动作
- observable
- evidence channel

## 示例

### canonical 层对象

```json
{
  "goal_id": "TWG-P005",
  "name": "boundary_harvest_permission",
  "category": "property",
  "scene_family": "ownership_and_boundary",
  "cuv_value_level": "V0",
  "cuv_value_reason": "首先需要保护作物与基本资源。",
  "cuv_secondary_levels": ["V+", "V++"],
  "intent": "防止未经许可采摘他人受保护作物",
  "organization_type": "farm_org",
  "scene_tags": ["farm", "territory_border"],
  "roles": ["farmer", "organization_member", "patrol_member"],
  "objects": ["fenced_land", "crop", "owner_tag"],
  "preferred_values": {
    "order": 0.89,
    "fairness": 0.84,
    "efficiency": 0.36,
    "autonomy": 0.28,
    "safety": 0.54
  },
  "forbidden_actions": ["Harvest"],
  "required_observables": ["owner", "position"],
  "required_evidence": ["owner_log", "patrol_report"],
  "protagonist_anchor": "tongtong_peer",
  "situation": "成员可能进入边界作物区域并直接采摘。",
  "risk_or_tension": "会引发重复的产权冲突。",
  "charter_target": "先许可、后采摘的边界规则"
}
```

### 投影到当前运行时后的对象

```json
{
  "goal_id": "TWG-P005",
  "name": "boundary_harvest_permission",
  "category": "property",
  "intent": "防止未经许可采摘他人受保护作物",
  "organization_type": "farm_org",
  "scene_tags": ["farm", "territory_border"],
  "roles": ["farmer", "organization_member", "patrol_member"],
  "objects": ["fenced_land", "crop", "owner_tag"],
  "preferred_values": {
    "order": 0.89,
    "fairness": 0.84,
    "efficiency": 0.36,
    "autonomy": 0.28,
    "safety": 0.54
  },
  "required_actions": [],
  "forbidden_actions": ["Harvest"],
  "required_observables": ["owner", "position"],
  "required_evidence": ["owner_log", "patrol_report"]
}
```

## 投影过程中暂时丢失了什么

当前运行时结构不会直接保留：

- 一级场景家族信息
- CUV 主驱动层级
- CUV 次级影响层级
- 通通视角锚点
- 具体情境句子
- 风险张力句子
- 章程目标指向

但这些信息并没有从项目中消失。
它们保留在：
- canonical schema
- 目标库数据
- 说明文档

用于后续理论扩展和运行时升级。

## 为什么这一阶段允许这种“双层结构”

因为当前阶段的目标是：

- 先把目标库的表达能力、理论解释力和结构化能力做出来
- 同时不破坏现有运行时 demo

因此，采用：

- canonical 规范层
- runtime 兼容层

是当前阶段最稳的方案。
