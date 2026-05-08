# TongWorld MVP：从原子管理目标到组织章程的结构化搜索原型

## 1. 目标与定位

这个 MVP 仍然聚焦原来的核心任务：

> `Atomic Management Goal -> Organizational Charter Clause`

但方法上不再把它看成一个纯文本生成问题，而是把它建模为：

- 在 `TongWorld` 动态物理-社会环境约束下，
- 从一个原子管理目标出发，
- 在结构化条款空间中进行搜索，
- 选出满足环境 grounding、程序完整性、价值偏好的一条章程条款。

因此，这个原型的重点不是“LLM 写章程”，而是：

- `AOG-style representation`
- `world-grounded constraints`
- `value vector`
- `explicit scoring`
- `MCMC-style search`

这更接近导师喜欢的思路：结构化表示、价值层、环境约束、概率搜索。

---

## 2. 核心思想

### 2.1 从文本生成改成结构优化

传统直觉写法是：

```text
goal text -> LLM -> charter text
```

本 MVP 的写法是：

```text
atomic goal + world model + seed template
-> clause graph
-> score + constraint check
-> MCMC-style search
-> best structured clause
-> optional text rendering
```

也就是说，章程生成被重新写成了一个受约束的结构搜索问题。

### 2.2 研究对象不是文本，而是结构化条款图

在这个原型里，最终优化对象不是一句章程话术，而是 `ClauseGraph`。

这个图里至少包含以下 typed nodes：

- `scope`
- `trigger`
- `required_action`
- `forbidden_action`
- `evidence`
- `exception`
- `enforcement`
- `appeal`

这样做的意义是：

- 便于对接 TongWorld 的动作、证据、角色、场景
- 便于做约束检查
- 便于后续做图搜索、图匹配、图学习
- 文本只是渲染层，而不是唯一表示层

---

## 3. 数学化问题表述

### 3.1 输入

定义一个原子管理目标：

```text
g = (id, category, intent, org, scenes, roles, objects, v_g)
```

其中：

- `id`：目标编号
- `category`：目标类别，如考勤、财产保护、任务履约
- `intent`：治理意图
- `org`：组织类型
- `scenes`：适用场景
- `roles`：涉及角色
- `objects`：涉及对象
- `v_g`：该目标的价值偏好向量

### 3.2 世界模型

定义 TongWorld 世界模型：

```text
w = (R, A, O, E, S)
```

其中：

- `R`：角色集合（roles）
- `A`：动作原语集合（actions）
- `O`：可观测量集合（observables）
- `E`：证据通道集合（evidence channels）
- `S`：场景集合（scenes）

在当前 MVP 中，典型元素包括：

- 角色：`waiter`, `cook`, `duty_manager`, `farmer`, `courier`, `patrol_member`
- 动作：`MoveTo`, `Interact`, `Craft`, `Speak`, `Patrol`, `Trade`, `CheckIn`, `CheckOut`, `Harvest`, `Deliver`
- 观测量：`hp`, `fatigue`, `thirst`, `position`, `owner`, `task_status`, `trust_score`
- 证据：`movement_log`, `state_log`, `owner_log`, `task_log`, `contract_log`, `patrol_report`

### 3.3 条款图表示

定义候选条款：

```text
c = (V_c, E_c, v_c)
```

其中：

- `V_c`：条款图节点集合
- `E_c`：图边集合
- `v_c`：该条款的价值向量

当前 MVP 里，`ClauseGraph` 主要使用 typed nodes，边结构预留但尚未充分展开。

### 3.4 优化目标

我们希望找到最优条款：

```text
c* = argmax_c J(c; g, w)
```

目标函数被分解为：

```text
J(c; g, w) =
  alpha_1 * S_goal(c, g)
+ alpha_2 * S_ground(c, w)
+ alpha_3 * S_exec(c, w)
+ alpha_4 * S_proc(c)
+ alpha_5 * S_value(c, g)
```

当前实现中的权重为：

```text
alpha_goal   = 0.28
alpha_ground = 0.24
alpha_exec   = 0.18
alpha_proc   = 0.14
alpha_value  = 0.16
```

### 3.5 硬约束

在 soft score 之外，还存在硬约束：

```text
GoalAlignment(c, g) >= 0.99
WorldGrounding(c, w) >= 0.60
Executability(c, w) >= 0.60
```

如果不满足硬约束，当前实现会对总分进行惩罚。

---

## 4. 价值向量设计

### 4.1 价值空间

当前 MVP 使用一个 5 维价值向量：

```text
v = [order, fairness, efficiency, autonomy, safety]
```

这不是完整 CUV 理论，只是借用了其中 `V` 的思想，用来表示：

- 不同原子目标对于规则的价值偏好不同
- 候选条款也有自己的价值倾向
- 搜索时希望找到价值风格与目标匹配的条款

### 4.2 目标价值向量与条款价值向量

每个原子目标附带一个目标价值向量：

```text
v_g = preferred_values(goal)
```

每个 seed template / 候选 clause 也有一个条款价值向量：

```text
v_c = value_vector(clause)
```

### 4.3 价值一致性打分

当前实现中，价值一致性通过类似 cosine similarity 的方式计算：

```text
S_value(c, g) = (cos(v_c, v_g) + 1) / 2
```

因此：

- 越接近目标价值偏好的条款，分数越高
- 搜索过程中可以通过局部更新 `v_c` 来贴近 `v_g`

---

## 5. 评分函数设计

当前评分由五部分组成。

### 5.1 目标覆盖分数 `S_goal`

衡量条款是否覆盖目标里明确要求或禁止的动作：

```text
S_goal(c, g) =
(# covered required actions + # covered forbidden actions)
/ (# total required + # total forbidden)
```

含义：

- 如果原子目标要求 `CheckIn`, `CheckOut`
- 而 clause graph 中的 `required_action` 节点确实出现了这些动作
- 则覆盖得分高

### 5.2 世界 grounding 分数 `S_ground`

衡量条款中出现的 observables / evidence 是否存在于 TongWorld world model 中：

```text
S_ground(c, w) = # grounded items / # checked items
```

含义：

- 如果条款引用了 `checkin_log`、`owner_log`、`task_log`
- 且这些证据通道在 TongWorld 已定义
- 则 grounding 分高

### 5.3 可执行性分数 `S_exec`

衡量条款中的 required / forbidden action 是否能映射到 TongWorld 动作原语：

```text
S_exec(c, w) = # executable action payloads / # action payloads
```

当前实现通过：

- world actions 直接匹配
- action alias 近似匹配

来判断是否可执行。

### 5.4 程序完整性分数 `S_proc`

衡量条款是否具有制度应有的程序部分：

```text
S_proc(c) = (I_exception + I_enforcement + I_appeal) / 3
```

也就是检查是否至少包含：

- `exception`
- `enforcement`
- `appeal`

### 5.5 总分

综合起来：

```text
J(c; g, w) =
0.28 * S_goal
+ 0.24 * S_ground
+ 0.18 * S_exec
+ 0.14 * S_proc
+ 0.16 * S_value
```

若硬约束不满足，则：

```text
J <- J - 0.20
```

---

## 6. AOG-style 表示

### 6.1 为什么说是 AOG-style

这个 MVP 还不是完整的 And-Or Graph，但已经具备 AOG 味道：

- 条款不是一句文本，而是 typed graph
- 不同节点类型对应制度成分
- 后续可以自然扩展出 `And` / `Or` 分支

例如：

- `trigger` 可以有多种替代触发条件 -> `Or`
- `exception` 可以有多种例外路径 -> `Or`
- `evidence` 可能需要多个证据同时满足 -> `And`
- `enforcement` 可以有分级处罚 -> `Or` / layered structure

### 6.2 当前 clause graph 的最小结构

```mermaid
graph TD
    G[Atomic Goal] --> C[ClauseGraph]
    C --> S1[scope]
    C --> T1[trigger]
    C --> R1[required_action]
    C --> F1[forbidden_action]
    C --> E1[evidence]
    C --> X1[exception]
    C --> N1[enforcement]
    C --> A1[appeal]
    C --> V1[value_vector]
```

### 6.3 后续可扩展为真正 And-Or Graph

```mermaid
graph TD
    C[Clause Root]
    C --> AND1[AND: core structure]
    AND1 --> Scope[Scope]
    AND1 --> Trigger[Trigger]
    AND1 --> Duty[Duty]
    AND1 --> Evidence[Evidence]

    Duty --> OR1[OR: obligation vs prohibition mix]
    OR1 --> Req[Required Actions]
    OR1 --> Forbid[Forbidden Actions]

    C --> OR2[OR: exception family]
    OR2 --> Ex1[medical emergency]
    OR2 --> Ex2[task conflict]
    OR2 --> Ex3[force majeure]

    C --> OR3[OR: appeal path]
    OR3 --> Ap1[manager review]
    OR3 --> Ap2[committee review]
```

---

## 7. 世界模型设计

### 7.1 World model 的作用

它的作用不是做仿真，而是做 `grounding`。

也就是说：

- 条款里提到的动作是否真实存在？
- 条款里依赖的证据是否真实存在？
- 条款涉及的角色和场景是否在 TongWorld 里合理？

没有这一步，章程会变成“好看但落不了地”的文本。

### 7.2 当前 world model 结构

```mermaid
graph LR
    W[TongWorldModel]
    W --> R[roles]
    W --> A[actions]
    W --> O[observables]
    W --> E[evidence channels]
    W --> S[scenes]
    W --> T[organization types]
```

### 7.3 当前定义的典型动作

当前 MVP 中使用的动作原语包括：

- `MoveTo`
- `Interact`
- `Craft`
- `Speak`
- `Patrol`
- `Trade`
- `SignContract`
- `PublishTask`
- `CheckIn`
- `CheckOut`
- `Harvest`
- `Deliver`

这使得条款可以和 TongWorld 中的任务、考勤、财产、交易等行为对接。

---

## 8. MCMC-style 搜索设计

### 8.1 搜索不是一次生成，而是逐步改写

当前 MVP 从一个 seed clause 出发，通过局部操作不断提出新候选条款。

局部操作包括：

- `add_missing_required_action`
- `add_missing_evidence`
- `add_exception`
- `add_appeal`
- `adjust_value_vector`
- `strengthen_enforcement`

这意味着搜索是在条款结构空间中做“局部图编辑”。

### 8.2 提案与接受机制

当前采用一个简化的 MCMC-style 规则：

1. 从当前条款 `c_t` 出发
2. 通过局部操作提出 `c'`
3. 计算分数差：

```text
delta = J(c') - J(c_t)
```

4. 按如下准则接受：

```text
accept if delta >= 0
or with probability exp(delta / T)
```

其中 `T` 为 temperature。

因此：

- 更优候选总是接受
- 略差候选有一定概率接受
- 这样可以避免过早卡在局部最优

### 8.3 搜索流程图

```mermaid
flowchart TD
    A[AtomicGoal] --> B[Seed ClauseGraph]
    B --> C[Score Current Clause]
    C --> D[Propose Local Edit]
    D --> E[Score Proposed Clause]
    E --> F{Accept?}
    F -- Yes --> G[Update Current Clause]
    F -- No --> H[Keep Current Clause]
    G --> I{Best So Far?}
    H --> D
    I -- Yes --> J[Update Best Clause]
    I -- No --> D
    J --> D
```

### 8.4 数学写法

把搜索过程写成：

```text
c_{t+1} ~ q(c' | c_t)
```

并按以下概率接受：

```text
P(accept) = min(1, exp((J(c') - J(c_t)) / T))
```

这不是严格完整的论文级 MCMC，但已经很好地展示了：

- 结构搜索
- 随机提案
- 分数驱动接受
- 概率优化过程

---

## 9. MVP 的模块化实现

### 9.1 文件结构

```text
tongworld_mvp/
  __init__.py
  representations.py
  world_model.py
  scoring.py
  search.py
example_mvp.py
TONGWORLD_MVP_README.md
```

### 9.2 模块职责

| 文件 | 功能 |
|---|---|
| `tongworld_mvp/representations.py` | 原子目标、条款图、价值向量辅助函数 |
| `tongworld_mvp/world_model.py` | TongWorld world model、seed templates、demo goals |
| `tongworld_mvp/scoring.py` | 显式打分函数与硬约束检查 |
| `tongworld_mvp/search.py` | MCMC-style 局部搜索 |
| `example_mvp.py` | 演示完整流程 |

### 9.3 代码与理论的对应关系

| 理论概念 | MVP 实现 |
|---|---|
| Atomic Goal | `AtomicGoal` |
| World Grounding | `TongWorldModel` |
| AOG-style 条款表示 | `ClauseGraph` |
| 价值向量 | `preferred_values`, `value_vector` |
| 目标函数 | `score_clause()` |
| MCMC-style 搜索 | `ClauseSearch.run()` |

---

## 10. 当前 demo 场景

当前 MVP 内置了 3 个 demo goals：

1. `attendance`
   - 餐厅成员按班次签到签退
2. `property_protection`
   - 防止未授权收获他人物资
3. `task_fulfillment`
   - 已接受的任务必须履约或透明 renegotiate

这些场景都直接取材于 TongWorld 环境：

- 考勤 / 排班 / checkin
- 财产权 / owner / patrol
- 任务发布 / 合同 / 履约

因此不是抽象空转，而是最小化贴合 TongWorld 环境。

---

## 11. 运行结果与现阶段观察

### 11.1 当前运行结果

运行：

```bash
python3 example_mvp.py
```

目前三个 demo goal 都能形成：

- 一个 seed clause
- 一个经过 MCMC-style 搜索后的 best clause
- 对应的 score breakdown
- 搜索 trace

### 11.2 当前结果的意义

这个原型已经证明：

- 该任务可以不依赖 LLM 作为核心求解器
- 可以先把章程生成写成一个结构化优化问题
- 价值、环境、程序完整性都能进入显式目标函数
- 搜索过程可以真正产生“从候选到最优”的优化痕迹

### 11.3 目前仍然是 MVP 的地方

当前版本仍然比较轻量：

- `ClauseGraph` 还是最小 typed graph，不是完整的层次 AOG
- `score_clause()` 还是 hand-crafted score
- `search operator` 数量有限
- `grounding` 主要依赖 world registry 和 action alias
- 还没有接真实 TongWorld runtime logs
- 还没有用统计学习方法学习 score 或 proposal

---

## 12. 这个 MVP 的意义

这个 MVP 的价值不在于“它已经是最终系统”，而在于它完成了关键转向：

### 从

- 文本到文本
- LLM 一次性生成
- 只看语言通顺

### 转到

- 结构到结构
- world-grounded representation
- 显式目标函数
- value-aware scoring
- MCMC-style search
- 可验证、可分析、可扩展

这就是它最适合在汇报中展示的地方。

---

## 13. 后续最自然的三步

### 13.1 做成更完整的 AOG

把当前 flat typed graph 扩成真正的 And-Or 结构：

- trigger alternatives
- exception families
- multi-level enforcement
- evidence composition

### 13.2 把 score 做成可学习模型

将 hand-crafted features 升级为：

- graph features
- learned scoring
- retrieval prior matching
- policy/value model for clause search

### 13.3 接真实 TongWorld world schema

从 TongWorld 文档和接口中正式抽取：

- roles
- actions
- observables
- evidence channels
- organization types

把 `world_model.py` 中的 registry 升级成正式数据文件。

---

## 14. 一句话总结

> 这个 MVP 把“从原子管理目标到组织章程”的任务，从一个依赖 LLM 的文本生成问题，转化成了一个在 TongWorld 世界模型约束下、带有价值向量和程序约束的 AOG-style 条款结构搜索问题。

这就是当前 MVP 最核心、也最值得汇报的贡献。
