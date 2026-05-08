# 原子管理目标结构化定义

## 目的

本文档定义 TongWorld 原子管理目标在第一阶段采用的**正式结构化定义**。

这一定义刻意保持与当前运行时 `AtomicGoal` 结构接近，对应代码位于：
`tongworld_charter_harness/src/tongworld_charter/representations.py:17`。

原因是当前阶段的目标不是重构运行链路，而是在**不破坏现有系统**的前提下，把上游“原子管理目标库”这层基础立住。

因此，这一结构化定义分为两层：

- **运行时兼容核心层**：可以直接投影到当前 `AtomicGoal`
- **规范扩展层**：补充场景、价值、张力、章程指向等上层信息

## 设计原则

- 尽量贴近当前运行时结构
- 明确以场景为主轴进行分类
- 明确接入本地 CUV 理论材料
- 保留 `原子管理目标 -> 章程条款` 主线
- 保持 TongWorld 视角与“通通”视角的世界内合理性
- 为未来迁移预留空间，但当前阶段不要求改动运行时

## 两层结构

### 一、运行时兼容核心层

这一层字段应当可以较容易投影到当前 `AtomicGoal` 数据结构中。

| 字段 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `goal_id` | string | 是 | 目标唯一编号 |
| `name` | string | 是 | 简短、稳定的目标名称 |
| `category` | string | 是 | 当前运行时可兼容的操作类别 |
| `intent` | string | 是 | 一句治理意图描述 |
| `organization_type` | string | 是 | 当前运行时组织类型标签 |
| `scene_tags` | string[] | 是 | 目标涉及的具体 TongWorld 场景 |
| `roles` | string[] | 是 | 受约束或参与该目标的角色 |
| `objects` | string[] | 是 | 被治理的对象、资源或记录 |
| `preferred_values` | object | 是 | 当前运行时使用的五维价值向量：`order / fairness / efficiency / autonomy / safety` |
| `required_actions` | string[] | 否 | 条款应要求执行的动作 |
| `forbidden_actions` | string[] | 否 | 条款应禁止的动作 |
| `required_observables` | string[] | 否 | 用于判断的状态或世界事实 |
| `required_evidence` | string[] | 否 | 用于支持判断的证据通道 |

### 二、规范扩展层

这一层字段是第一阶段新增的规范化字段，用于提升 schema 的理论清晰度和后续扩展能力，但当前运行时不直接消费。

| 字段 | 类型 | 必填 | 含义 |
| --- | --- | --- | --- |
| `scene_family` | string | 是 | 一级场景分类，是当前目标库的主分类轴 |
| `cuv_value_level` | string | 是 | 该目标主要由哪一层 CUV 价值空间驱动：`V0 / V+ / V++` |
| `cuv_value_reason` | string | 是 | 说明为什么该目标主要由这一层价值驱动 |
| `cuv_secondary_levels` | string[] | 否 | 该目标在制度化后还会进一步稳定或影响的其他价值层 |
| `protagonist_anchor` | string | 是 | 该目标相对于“通通”所处的位置：如 `tongtong_self / tongtong_peer / tongtong_group / mixed_world_actor` |
| `situation` | string | 是 | 导致治理需求出现的具体情境 |
| `risk_or_tension` | string | 是 | 如果不治理，会出现什么风险或张力 |
| `charter_target` | string | 是 | 这一目标后续要落成什么类型的章程约束 |
| `world_plausibility_note` | string | 否 | 说明该目标为什么在 TongWorld 中是世界内合理的 |
| `projection_hint` | object | 否 | 投影到当前运行时结构时的补充说明 |

## 规范示例

```json
{
  "goal_id": "TWG-P001",
  "name": "service_shift_arrival",
  "category": "attendance",
  "scene_family": "service_coordination",
  "cuv_value_level": "V+",
  "cuv_value_reason": "该目标主要由成员之间的责任关系与协同义务驱动。",
  "cuv_secondary_levels": ["V++"],
  "intent": "确保被分配到共享服务任务的成员按时到场并完成签到",
  "organization_type": "restaurant_org",
  "scene_tags": ["restaurant"],
  "roles": ["waiter", "cook", "duty_manager"],
  "objects": ["shift", "checkin_record", "checkout_record"],
  "preferred_values": {
    "order": 0.88,
    "fairness": 0.72,
    "efficiency": 0.90,
    "autonomy": 0.30,
    "safety": 0.35
  },
  "required_actions": ["CheckIn", "CheckOut"],
  "forbidden_actions": [],
  "required_observables": ["shift_schedule", "checkin_record", "checkout_record"],
  "required_evidence": ["checkin_log", "checkout_log"],
  "protagonist_anchor": "tongtong_group",
  "situation": "共享服务开始时，成员可能迟到或未完成签到。",
  "risk_or_tension": "会导致分工混乱、责任不清、后续复核困难。",
  "charter_target": "共享服务轮班到岗与签退约束",
  "world_plausibility_note": "这是一条在 TongWorld 中自然出现的协作规则，而不是照搬成人组织考勤制度。"
}
```

## 字段解释

### `category`

`category` 主要用于**保持与当前运行时兼容**，而不是最终的本体分类轴。

在第一阶段，它尽量贴近当前系统已存在的类别：

- `attendance`
- `property`
- `task_execution`

这样做的目的是：在引入更丰富的 `scene_family` 结构时，不破坏现有运行链路。

### `scene_family`

`scene_family` 是当前目标库真正的一阶分类轴。

它回答的问题是：

```text
这个治理问题是在哪一类 TongWorld 场景中出现的？
```

例如：
- `service_coordination`
- `production_and_cultivation`
- `delivery_and_fulfillment`
- `exchange_and_commitment`
- `ownership_and_boundary`
- `public_order_and_patrol`
- `organization_and_dispute`

### `cuv_value_level`

本地 AGI 理论材料 `AGI/通用人工智能——标准、评级、测试与架构.pdf` 与
`AGI/AGI formalism in CUV-space.pdf` 都明确指出：

- `CUV = Cognition / U / Value`
- 其中 `V` 空间具有层级结构

在当前项目中，每一个原子管理目标都应记录其**主要价值驱动层级**：

- `V0`：个体利益层，偏健康、安全、温饱、舒适、整洁等
- `V+`：个体与个体交互层，偏认可、隐私、归属、责任、礼节、名誉等
- `V++`：个体与群体 / 利益共同体层，偏秩序、治理、文明、法治、程序等

特别注意：

- `V0 / V+ / V++` 不是一个目标的“三个数值状态”
- 它们是**价值空间的层级**
- 它们回答的是：为什么这个目标会被优先制度化

### `cuv_value_reason`

该字段用于简要说明：为什么该目标主要由该层价值驱动。

要求：
- 要具体
- 不要只写抽象口号

### `cuv_secondary_levels`

很多原子目标虽然由某一价值层首先驱动，但在制度化后会进一步稳定更高层的价值结构。

例如：
- 一个保护作物边界的目标可能首先来自 `V0`（生存 / 资源保护）
- 但它也会加强 `V+`（人与人之间的许可与边界）
- 进一步还可能支撑 `V++`（群体秩序）

### `protagonist_anchor`

这一字段用于防止目标库滑向抽象的成人制度语言。

它回答的问题是：

```text
这个目标与“通通”的世界位置是什么关系？
```

第一阶段当前允许值：
- `tongtong_self`
- `tongtong_peer`
- `tongtong_group`
- `mixed_world_actor`

### `situation` 与 `risk_or_tension`

这两个字段使原子目标的生成过程变得可复现。

- `situation`：具体情境是什么
- `risk_or_tension`：如果没有规则，会出什么问题

没有这两个字段，原子目标就容易退化成口号式描述，而不是可推导对象。

### `charter_target`

这一字段用于保留项目主线：

```text
原子管理目标 -> 章程条款
```

它表达的是：
- 该目标最终想要落成哪类制度化约束

## CUV 接入与运行时价值投影

当前 canonical schema 已明确接入 CUV，
但运行时系统仍然依赖 `preferred_values` 这一五维工程向量：

- `order`
- `fairness`
- `efficiency`
- `autonomy`
- `safety`

在第一阶段应这样理解：

- `cuv_value_level` 表达的是理论层上的价值驱动来源
- `preferred_values` 表达的是当前工程系统用于评分与搜索的局部价值投影

因此：

- `preferred_values` 不是完整的 CUV `V` 空间
- 它只是当前系统中可计算、可比较的价值近似表示

第一阶段要求：
- 五个维度都应存在，即使某些值较低

## 兼容性规则

一个 canonical 原子目标若要被视为**运行时兼容**，则至少要满足：

- 核心层字段可以投影到当前 `AtomicGoal`
- `category` 必须使用当前运行时可接受的类别
- `scene_tags` / `roles` / `actions` / `observables` / `evidence` 尽量使用当前 TongWorld world model 中已有词汇
- 扩展层字段即使当前不被运行时消费，也不能与核心层矛盾

## TongWorld 化的“章程”理解

本项目中的“章程条款”并不是现实成人组织制度的直接照搬。

这里的“章程”更准确地说，是：

- 在 TongWorld 中能够稳定治理共享生活、协作、交易、边界、巡逻、纠纷处理的规则表达

一个好的原子目标应当听起来像：

- 在 TongWorld 中自然会出现的规则需求
- 后续能够被制度化写成条款的治理问题
- 与场景、角色、对象、状态、证据相联系的结构化输入

一个不好的原子目标往往像：

- 成人组织管理口号
- 与 TongWorld 场景脱节的抽象法理概念
- 无法观测、无法举证、无法落地的道德要求

## 当前阶段的非目标

这一结构化定义当前还**不**直接承担以下任务：

- 取代运行时 `AtomicGoal` 数据结构
- 重写 `seed_goals.json`
- 一次性解决后续所有法律 / 制度本体问题
- 直接完成 AOG 迁移与条款渲染
