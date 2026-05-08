# 字段中英对照与用途说明

本文档解释项目数据与代码中常见英文字段的中文含义。

目的不是逐字翻译，而是说明：

- 这个 key 在表达什么
- 为什么需要它
- 后续生成章程时怎么用

---

## 1. 原子管理目标字段

适用文件：

- `data/atomic_goal_library_v1.json`
- `data/atomic_goal_pilot_v1.json`
- `data/seed_goals.json`

原子管理目标可以理解为：

```text
一个足够小、足够具体、可以被章程制度化的治理需求。
```

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `goal_id` | 目标编号 | 每条原子目标的唯一编号，用来追踪样例、测试、映射和后续生成结果。 |
| `name` | 目标短名 | 给目标一个稳定的机器可读短名，方便文件、代码、表格引用。 |
| `category` | 运行时类别 | 当前代码能直接识别的粗分类，如 `attendance`、`property`、`task_execution`。主要为了兼容现有生成链路。 |
| `scene_family` | 场景家族 | 更适合人理解的一级分类轴，说明这个治理问题属于哪类 TongWorld 场景。 |
| `intent` | 治理意图 | 一句话说明这个目标想解决什么问题。后续章程生成会围绕它组织规则。 |
| `organization_type` | 组织类型 | 说明这条目标发生在哪类组织中，如餐厅、农庄、商队、巡逻组织。 |
| `scene_tags` | 场景标签 | 具体发生场景，如 `restaurant`、`farm`、`shop`。用于判断规则能否落在 world model 里。 |
| `roles` | 相关角色 | 受约束或参与治理的角色，如侍者、农人、巡守。后续会进入章程的 `Scope`。 |
| `objects` | 相关对象 | 被治理的对象、资源或记录，如班次、作物、契约记录。后续会进入章程的 `Scope`。 |
| `preferred_values` | 偏好价值向量 | 当前工程评分用的五维价值偏好，表示这条目标更重视秩序、公平、效率、自治还是安全。 |
| `required_actions` | 必须动作 | 章程应要求做的动作，如签到、递送。后续会进入 `NormBody`。 |
| `forbidden_actions` | 禁止动作 | 章程应禁止做的动作，如未经许可采收。后续会进入 `NormBody`。 |
| `required_observables` | 必需可观测量 | 判断规则是否被触发或是否完成时，需要能观察到的世界状态。 |
| `required_evidence` | 必需证据渠道 | 复核、举证、处罚时需要依赖的记录或证据来源。 |
| `cuv_value_level` | CUV 主要价值层级 | 说明这个目标主要由哪一层价值驱动：个体利益、人与人关系，还是群体秩序。 |
| `cuv_value_reason` | CUV 价值理由 | 解释为什么该目标属于这个主要价值层级，避免只写抽象标签。 |
| `cuv_secondary_levels` | 次要价值层级 | 说明制度化之后还会影响哪些其他价值层级。 |
| `protagonist_anchor` | 主体锚点 | 说明目标与“通通”的关系，是通通自己、同伴、群体，还是混合世界角色。 |
| `situation` | 具体情境 | 目标发生的具体场景描述。它回答“为什么会出现这个治理需求”。 |
| `risk_or_tension` | 风险或张力 | 如果不建立规则，会出现什么混乱、冲突或不公平。 |
| `charter_target` | 章程指向 | 说明这个目标最后想落成哪类章程约束。 |
| `world_plausibility_note` | 世界合理性说明 | 说明这个目标为什么是 TongWorld 内部自然会出现的问题，而不是硬套现实成人制度。 |

### 1.1 `preferred_values` 五维价值向量

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `order` | 秩序 | 规则是否有助于减少混乱、稳定协作。 |
| `fairness` | 公平 | 规则是否有助于责任、收益、处罚更公平。 |
| `efficiency` | 效率 | 规则是否有助于更快完成任务、减少协调成本。 |
| `autonomy` | 自治 | 规则是否保留成员选择空间，避免过度管控。 |
| `safety` | 安全 | 规则是否有助于减少伤害、风险或资源损失。 |

注意：

- 这些不是道德评价，而是当前评分系统使用的工程向量。
- 一个目标可以同时重视多个维度。
- 后续 AOG 评分会比较目标的 `preferred_values` 和生成章程的 `value_vector`。

### 1.2 常见分类值

| 英文值 | 中文解释 | 用途说明 |
| --- | --- | --- |
| `attendance` | 出勤 / 在岗类 | 与到岗、签到、值守、交接有关。 |
| `property` | 产权 / 边界类 | 与作物、工具、保留物、所有权边界有关。 |
| `task_execution` | 任务履约 / 程序类 | 与递送、契约、复核、纠纷处理有关。 |
| `service_coordination` | 服务协同类 | 多人共同服务或轮班协作场景。 |
| `production_and_cultivation` | 生产与种植类 | 农作、工具、共享资源等生产场景。 |
| `delivery_and_fulfillment` | 配送与履约类 | 接单、递送、完成任务、延期通知等场景。 |
| `exchange_and_commitment` | 交换与承诺类 | 交易、契约、付款、承诺履行等场景。 |
| `ownership_and_boundary` | 产权与边界类 | 所有权、进入边界、采收许可等场景。 |
| `public_order_and_patrol` | 公共秩序与巡逻类 | 巡守、异常报告、公共秩序维护等场景。 |
| `organization_and_dispute` | 组织与纠纷处理类 | 申诉、复核、调解、争议处理等场景。 |

---

## 2. TongWorld 世界模型字段

适用文件：

- `data/world_model.json`

世界模型可以理解为：

```text
当前 TongWorld 里“确实存在、能被章程引用”的角色、动作、状态、证据和场景清单。
```

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `roles` | 角色集合 | 世界中存在的角色。目标或章程引用的角色必须能在这里找到。 |
| `actions` | 动作集合 | 世界中允许被规则约束的动作原语。章程要求或禁止的动作必须落在这里。 |
| `observables` | 可观测量集合 | 世界中能被观察或读取的状态、位置、记录、标志。用于触发和可执行性判断。 |
| `evidence_channels` | 证据渠道集合 | 可用于复核、申诉、处罚的证据来源，如日志、报告、登记。 |
| `scenes` | 场景集合 | 目标和章程可以落地的具体场景。 |
| `organization_types` | 组织类型集合 | 当前世界支持的组织类型，如餐厅组织、农庄组织、商贸组织。 |

### 2.1 世界模型为什么重要

如果一个章程条款引用了 world model 里没有的动作或证据，它就可能“听起来合理，但无法在 TongWorld 中执行”。

例如：

- 如果 `CheckIn` 不在 `actions` 里，就不能要求成员签到。
- 如果 `checkin_log` 不在 `evidence_channels` 里，就很难证明某人是否签到。
- 如果 `restaurant` 不在 `scenes` 里，餐厅出勤条款就没有明确落点。

---

## 3. 环境约束模型字段

适用文件：

- `data/environment_constraints_v1.json`

环境约束模型可以理解为：

```text
从“原子目标”走向“可落地章程”之前，需要检查的世界条件。
```

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `metadata` | 元信息 | 记录文件名称、版本、阶段、用途和来源。 |
| `formalism` | 形式化定义 | 用公式说明世界、约束、可执行性、可举证性的基本定义。 |
| `world_vocab_snapshot` | 世界词表快照 | 保存当前 world model 的角色、动作、证据等清单快照。 |
| `constraint_families` | 约束家族 | 按治理问题类型整理的环境约束集合。 |
| `charter_element_requirements` | 章程要素需求 | 说明章程的 Scope、Trigger、NormBody 等部分分别依赖哪些世界元素。 |

### 3.1 `metadata` 子字段

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `name` | 名称 | 这个约束文件的中文名称。 |
| `version` | 版本 | 当前约束模型版本。 |
| `phase` | 阶段 | 对应项目计划中的哪个周期。 |
| `purpose` | 用途 | 说明这个文件解决什么问题。 |
| `source_goal_library` | 来源目标库 | 说明该约束模型从哪个原子目标库归纳而来。 |
| `world_model` | 来源世界模型 | 说明该约束模型依赖哪个 world model。 |

### 3.2 `formalism` 子字段

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `world_tuple` | 世界五元组 | 把世界写成 `W = (R, A, O, E, S)`，即角色、动作、可观测量、证据、场景。 |
| `constraint_tuple` | 约束五元组 | 把某类章程要素的需求写成 `K_f = (R_f, A_f, O_f, E_f, S_f)`。 |
| `goal_demand` | 目标需求 | 表达一个原子目标对世界元素的需求集合。 |
| `executability_indicator` | 可执行性指标 | `Exec(g, W)`，判断目标在当前世界中是否有足够动作/状态支持执行。 |
| `evidentiary_indicator` | 可举证性指标 | `Ev(g, W)`，判断目标是否有足够证据渠道支持复核和处罚。 |
| `coverage_ratio` | 覆盖率 | 计算某类需求被 world model 覆盖了多少。 |

### 3.3 `constraint_families` 子字段

每个约束家族，例如 `attendance_presence`、`property_boundary`，通常都有以下字段。

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `description` | 描述 | 说明这个约束家族对应什么治理问题。 |
| `goal_ids` | 关联目标编号 | 哪些原子目标属于这个约束家族。 |
| `scene_families` | 关联场景家族 | 这个约束家族覆盖哪些场景类型。 |
| `charter_focus` | 重点约束槽位 | 该家族最需要加强约束检查的章程槽位；它不是完整章程结构清单。完整章程默认仍需要 `Scope / Trigger / NormBody / EvidencePolicy / Procedure`。 |
| `constraint_tuple` | 约束五元组 | 该家族需要哪些角色、动作、可观测量、证据和场景。 |
| `dominant_cuv_levels` | 主导 CUV 层级 | 这个约束家族主要服务哪些价值层级。 |
| `executability_notes` | 可执行性说明 | 为什么这些动作/状态足以支持执行，或哪里仍有风险。 |
| `evidentiary_notes` | 可举证性说明 | 为什么这些证据渠道足以支持复核，或哪里仍有风险。 |

### 3.4 `constraint_tuple` 子字段

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `roles` | 所需角色 | 这类规则需要哪些角色存在。 |
| `actions` | 所需动作 | 这类规则需要哪些动作原语存在。 |
| `observables` | 所需可观测量 | 这类规则需要哪些状态或记录可被观察。 |
| `evidence_channels` | 所需证据渠道 | 这类规则需要哪些日志、报告或登记来支持判断。 |
| `scenes` | 所需场景 | 这类规则在哪些场景中成立。 |

### 3.5 `charter_element_requirements` 子字段

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `Scope` | 适用范围 | 章程管谁、在哪里、对什么对象生效。 |
| `Trigger` | 触发条件 | 什么事件、时间或状态会激活这条章程。 |
| `NormBody` | 规范主体 | 被激活后要求做什么、禁止做什么。 |
| `EvidencePolicy` | 证据策略 | 判断合规、复核、处罚需要哪些证据。 |
| `Procedure` | 程序条款 | 例外、惩处、申诉、复核如何落地。 |
| `depends_on` | 依赖元素 | 该章程要素依赖 world model 中哪些类别。 |
| `mathematical_form` | 数学表达 | 用集合或公式表达该依赖关系。 |
| `notes` | 说明 | 用自然语言解释这个依赖为什么重要。 |

---

## 4. AOG 字段与节点类型

适用代码：

- `src/tongworld_charter/charter_aog.py`
- `src/tongworld_charter/aog_assembly.py`

AOG 可以理解为：

```text
把一条章程拆成“必须同时存在的部分”和“可以选择的制度分支”的结构图。
```

### 4.1 AOG 对象字段

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `clause_id` | 条款编号 | 当前 AOG 对应的章程条款编号。 |
| `title` | 标题 | 当前 AOG 的简短标题，通常来自原子目标名称。 |
| `root_id` | 根节点编号 | 指向整棵 AOG 的入口节点。 |
| `nodes` | 节点集合 | 图中所有节点。 |
| `edges` | 边集合 | 节点之间的连接关系。 |
| `parameters` | 参数表 | 当前选择出的阈值、时间窗口等参数。 |
| `value_vector` | 价值向量 | 当前章程整体体现的工程价值偏好。 |
| `metadata` | 元信息 | 记录目标编号、类别、装配选择等辅助信息。 |

### 4.2 AOG 节点字段

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `node_id` | 节点编号 | 图中节点的唯一编号。 |
| `kind` | 节点种类 | 表示这是根节点、AND 节点、OR 节点还是终端节点。 |
| `slot_type` | 槽位类型 | 表示这个节点属于章程的哪一类语义槽位。 |
| `label` | 标签 | 节点展示给人看的名字，可能是候选名、动作名、证据名或参数值。 |
| `children` | 子节点列表 | 当前节点下面连接了哪些子节点。 |
| `selection_mode` | 选择模式 | 对 OR 节点说明是择一、选一组，还是可选。 |
| `payload` | 载荷 | 保存来源、分数提示、参数名等附加信息。 |

### 4.3 AOG 边字段

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `source` | 起点节点 | 边从哪个节点出发。 |
| `target` | 终点节点 | 边指向哪个节点。 |
| `relation` | 关系类型 | 说明这条边是在展开结构、包含子项，还是绑定参数。 |

### 4.4 `kind` 节点种类

| 英文值 | 中文名 | 用途说明 |
| --- | --- | --- |
| `clause_root` | 条款根节点 | 整条章程 AOG 的入口。 |
| `and` | AND 全选节点 | 子节点都要成立，表示合取关系。 |
| `or` | OR 分支选择节点 | 子节点是可选择分支，具体怎么选由 `selection_mode` 说明。 |
| `terminal` | 终端节点 | 真正写进章程或用于评分的最小内容。 |

### 4.5 `selection_mode` 选择模式

| 英文值 | 中文名 | 用途说明 |
| --- | --- | --- |
| `exclusive` | 择一 | 子节点中选择一个。 |
| `set` | 选一组 | 可以选择多个子节点组成集合。 |
| `optional` | 可选 | 这个分支可以存在，也可以不选。 |

### 4.6 常见 `slot_type`

| 英文值 | 中文名 | 用途说明 |
| --- | --- | --- |
| `scope` | 适用范围 | 管谁、在哪、涉及什么对象。 |
| `trigger` | 触发条件 | 什么条件会激活规则。 |
| `norm_body` | 规范主体 | 规则激活后要求或禁止什么。 |
| `evidence_policy` | 证据策略 | 用什么证据判断和复核。 |
| `procedure` | 程序条款 | 例外、惩处、申诉等程序安排。 |
| `role_set` | 角色集合 | 本条规则涉及的角色。 |
| `scene_set` | 场景集合 | 本条规则生效的场景。 |
| `object_set` | 对象集合 | 本条规则涉及的物品、记录或资源。 |
| `event_trigger` | 事件触发 | 某个事件发生时触发。 |
| `time_trigger` | 时间触发 | 到了某个时间或时间窗口时触发。 |
| `state_trigger` | 状态触发 | 某个状态被观察到时触发。 |
| `obligation` | 义务规范 | 要求做某些动作。 |
| `prohibition` | 禁止规范 | 禁止做某些动作。 |
| `mixed_norm` | 混合规范 | 同时包含义务和禁止。 |
| `required_action` | 必为动作 | 必须执行的具体动作。 |
| `forbidden_action` | 禁为动作 | 不得执行的具体动作。 |
| `single_evidence` | 单证据策略 | 一个证据即可支持判断。 |
| `multi_evidence_and` | 多证据合取 | 多个证据都要共同支持判断。 |
| `multi_evidence_or` | 多证据析取 | 多个证据任一即可支持初步判断。 |
| `evidence_atom` | 证据原子 | 单个证据项或证据渠道。 |
| `exception_branch` | 例外分支 | 处理什么情况下可以豁免。 |
| `exception` | 例外条款 | 具体例外情形。 |
| `enforcement_branch` | 惩处分支 | 违规后如何处理的分支。 |
| `enforcement` | 惩处条款 | 具体惩处方式。 |
| `appeal_branch` | 申诉分支 | 被处罚后如何申诉的分支。 |
| `appeal` | 申诉条款 | 具体申诉渠道。 |
| `trigger_parameter` | 触发参数 | 触发条件里的时间窗口、阈值等参数。 |
| `enforcement_parameter` | 惩处参数 | 惩处条件中的重复次数、阈值等参数。 |
| `appeal_parameter` | 申诉参数 | 申诉窗口、截止时间等参数。 |
| `parameter` | 参数值 | 具体参数赋值，如 `appeal_window_hours=24`。 |
| `value` | 价值 | 价值相关节点，预留给后续更细粒度价值建模。 |
| `text_atom` | 文本原子 | 自由文本或结构占位。 |

### 4.7 AOG 边关系 `relation`

| 英文值 | 中文名 | 用途说明 |
| --- | --- | --- |
| `expands_to` | 展开为 | 根节点展开到下一层结构。 |
| `contains` | 包含 | 一个结构节点包含子槽位、子分支或终端内容。 |
| `binds_parameter` | 绑定参数 | 某个分支绑定具体参数值。 |

---

## 5. 候选生成与评分字段

这些字段通常出现在候选生成、AOG 装配或前端展示中。

| 英文字段 | 中文名 | 用途说明 |
| --- | --- | --- |
| `slot_type` | 槽位类型 | 这个候选要填入哪个 AOG 槽位。 |
| `payloads` | 载荷列表 | 这个候选真正携带的内容，可以是一组动作、证据、角色或参数值。 |
| `source` | 来源 | 候选来自规则模板、世界模型推导，还是其他来源。 |
| `score_hint` | 分数提示 | 候选生成阶段给出的先验分，用来帮助初始装配选择候选。 |
| `metadata` | 附加信息 | 保存参数名、原始值、候选来源说明等信息。 |
| `items` | 候选项列表 | 前端展示某个槽位下有哪些候选。 |
| `count` | 数量 | 候选项个数。 |
| `hard_constraints_ok` | 硬约束是否通过 | 评分结果中表示是否满足必需动作、证据、角色等硬条件。 |
| `violations` | 违反项 | 评分时发现的缺失或不合规问题。 |
| `goal_alignment` | 目标对齐分 | 生成章程是否覆盖原子目标要求的必为/禁为动作。 |
| `world_grounding` | 世界落地分 | 章程引用的角色、动作、证据等是否存在于 world model。 |
| `executability` | 可执行性分 | 章程动作是否有可观察状态或证据支撑执行。 |
| `procedural` | 程序完备分 | 是否包含例外、惩处、申诉等程序要素。 |
| `value_alignment` | 价值对齐分 | 生成章程的价值向量是否接近原子目标偏好。 |
| `compatibility` | 内部相容分 | 章程内部动作、证据、参数是否相互匹配。 |
| `total` | 总分 | 多个评分维度加权后的总体分数。 |

---

## 6. 最小阅读顺序

如果只想快速看懂项目数据，建议按这个顺序读：

1. 先看 `data/atomic_goal_library_v1.json` 里的 `intent`、`situation`、`risk_or_tension`、`charter_target`。
2. 再看 `roles`、`objects`、`required_actions`、`forbidden_actions`、`required_evidence`。
3. 然后用 `data/world_model.json` 确认这些角色、动作、证据是否真的存在。
4. 最后看 `data/environment_constraints_v1.json`，理解每类规则需要哪些世界条件。

---

## 7. 一句话总结

```text
原子目标字段说明“为什么需要规则”；
world model 字段说明“世界里有什么”；
环境约束字段说明“规则要落地需要什么条件”；
AOG 字段说明“章程条款如何被结构化组装”。
```
