# 章程要素—环境约束映射表

## 目的

本文档的作用，是把章程表示层和 TongWorld 环境约束层连接起来。

第一阶段主要回答的是：

```text
哪些治理问题值得被制度化？
```

第二阶段主要回答的是：

```text
这些制度化问题要想真正落地，TongWorld 中必须具备哪些世界元素？
```

## 形式化设定

设 TongWorld 环境为：

```text
W = (R, A, O, E, S)
```

其中：
- `R`：角色集合（roles）
- `A`：动作集合（actions）
- `O`：可观测状态集合（observables）
- `E`：证据通道集合（evidence channels）
- `S`：场景集合（scenes）

对于一个章程要素家族 `f`，定义其环境需求五元组为：

```text
K_f = (R_f, A_f, O_f, E_f, S_f)
```

当且仅当：

```text
K_f ⊆ W
```

时，该章程要素才能认为在 TongWorld 中具备基本落地条件。

## 总映射表

| 章程要素 | 依赖的环境元素 | 作用 |
| --- | --- | --- |
| `Scope` | 角色、场景、对象 | 确定规则对谁适用、在哪适用、约束什么 |
| `Trigger` | 动作、状态、场景 | 确定规则在什么条件下被触发 |
| `NormBody` | 动作、角色、对象 | 确定必须做什么 / 不得做什么 |
| `EvidencePolicy` | observable、evidence channel | 确定靠什么支撑判断和复核 |
| `Procedure` | 角色、动作、observable、evidence channel | 确定例外、复核、申诉、处罚等程序如何落地 |

## 分项解释

### 1. Scope

形式化地说：

```text
Scope(c) requires RoleSet(c) ⊆ R, SceneSet(c) ⊆ S, ObjectSet(c) ⊆ X_g
```

直观理解：
- 如果没有角色，规则不知道在约束谁
- 如果没有场景，规则不知道在哪里生效
- 如果没有对象，财产类、履约类规则就会变得模糊

### 2. Trigger

形式化地说：

```text
Trigger(c) requires Event/State references grounded in A or O under some s ∈ S
```

直观理解：
- 一个触发条件必须依附在“可观察到的动作事件”或“可判断的状态变化”上
- 纯粹隐藏在内部的恶意、态度或抽象道德动机，不适合作为当前 TongWorld 的强触发条件

### 3. NormBody

形式化地说：

```text
Norm(c) is executable only if each regulated action belongs to A
```

直观理解：
- 如果 TongWorld 里没有对应动作原语，这条规范就不可执行
- 如果没有角色能实际承担该动作，这条规范也只是空话

### 4. EvidencePolicy

形式化地说：

```text
Evidence(c) is admissible only if observables ∈ O and evidence channels ∈ E
```

直观理解：
- 一条规则即使价值上合理，也可能因为缺证据基础而无法成立
- 财产类、履约类、纠纷类规则通常都不能只靠单一证据通道

### 5. Procedure

形式化地说：

```text
Procedure(c) is viable only if review / appeal / enforcement branches can be assigned to real roles and supported by evidence
```

直观理解：
- 程序性条款最容易看起来合理、实际落不下去
- 申诉、复核、处罚，必须有人能做、证据能支撑、状态能变化

## 约束家族与章程要素的典型对应

| 约束家族 | 主要章程要素 | 典型环境锚点 |
| --- | --- | --- |
| `attendance_presence` | `Scope`、`Trigger`、`NormBody`、`EvidencePolicy` | `CheckIn`、`CheckOut`、`shift_schedule`、`checkin_log`、`checkout_log` |
| `task_fulfillment` | `Trigger`、`NormBody`、`EvidencePolicy`、`Procedure` | `Deliver`、`task_status`、`task_log`、`contract_log` |
| `exchange_commitment` | `Trigger`、`NormBody`、`EvidencePolicy`、`Procedure` | `SignContract`、`Trade`、`contract_status`、`contract_log` |
| `property_boundary` | `Scope`、`Trigger`、`NormBody`、`EvidencePolicy`、`Procedure` | `Harvest`、`Interact`、`owner`、`owner_log`、`patrol_report` |
| `public_order_patrol` | `Scope`、`Trigger`、`NormBody`、`EvidencePolicy`、`Procedure` | `Patrol`、`patrol_flag`、`patrol_report`、`position` |
| `dispute_review` | `EvidencePolicy`、`Procedure`、`Appeal`、`Enforcement` | `owner_log`、`patrol_report`、`social_graph_log`、`trust_score` |

## 为什么这一层很重要

这一层是从“原子管理目标”走向后续 AOG 的关键桥梁。

整体链路可以写成：

```text
原子管理目标
-> 环境约束五元组
-> 章程要素的世界落点
-> AOG 组装
-> 搜索 / 评分
-> 章程条款
```

如果缺少这一层，后续生成出来的条款很可能“听起来合理”，但实际上并不 grounded in TongWorld。
