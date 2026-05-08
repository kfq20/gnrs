# 组织章程 AOG 原型阶段成果说明（5/8-5/21）

本文档用于汇报“组织章程 AOG 原型”阶段当前已经完成的内容。阶段目标是：构建章程条款的 AOG 结构表示，支持核心槽位、参数节点和价值向量，并产出 AOG 表示代码原型、设计文档、典型条款实例图。

当前结论是：AOG 原型已经形成可运行闭环。系统已经能够从原子目标出发，结合 TongWorld / AI-town 的真实字段，生成候选槽位，装配成章程 AOG，进行结构化打分，并通过 MCMC-style search 搜索更合适的条款结构。这个阶段已经不只是“写文档”或“手工编规则”，而是有一套可执行的结构化中间层。

## 一、这个阶段解决的问题

前两个阶段主要回答两个问题。第一阶段回答“目标是什么”：把组织管理目标整理成原子目标库，并给出 schema、分类法和 CUV 价值层级。第二阶段回答“世界允许什么”：把角色、动作、状态、证据、场景等环境约束整理出来，并开始接入真实 AI-town 字段。

AOG 阶段回答的是第三个问题：“一个价值驱动的原子目标，如何变成可执行、可举证、可搜索的章程条款结构？”

如果直接让 LLM 从目标写章程，结果容易变成自然语言作文。AOG 的作用是把中间过程显式化：条款必须有适用范围、触发条件、规范主体、证据策略、程序分支、参数节点和价值向量。这样后续 LLM 只是负责把已经成型的结构表达成自然语言，而不是凭空发明规则。

## 二、当前已经完成的代码原型

当前 AOG 结构表示的核心代码位于 `src/tongworld_charter/charter_aog.py`。其中已经定义了 `CharterAOG`、`AOGNode`、`AOGEdge`、`NodeKind`、`SlotType` 和 `SelectionMode`。这说明章程条款已经可以被表示成一个 And-Or Graph，而不是只保存在普通文本里。

AOG 的装配逻辑位于 `src/tongworld_charter/aog_assembly.py`。它负责把候选槽位组装成完整图结构。当前装配出来的 AOG 顶层结构包括五个主要部分：Scope、Trigger、Norm Body、Evidence Policy、Procedure。Scope 用来表达适用角色、场景和对象；Trigger 用来表达何时检查规则；Norm Body 用来表达义务和禁止；Evidence Policy 用来表达哪些证据共同支持判断；Procedure 用来表达例外、处置和申诉。

候选生成逻辑位于 `src/tongworld_charter/candidate_generators.py`。它现在包括三类候选来源：第一类是 rule-based template，保证旧 MVP 的抽象目标还能跑；第二类是 world-derived candidate，从世界模型里找可支持的动作、场景和证据；第三类是 AI-town-derived candidate，直接从 AI-town 的真实房间、动作、资源和证据投影生成 AOG terminal。

AOG 打分逻辑位于 `src/tongworld_charter/aog_scoring.py`。原始打分包括 goal alignment、world grounding、executability、procedural completeness、value alignment、compatibility。AI-town 接入后又增加了 real-data grounding，也就是检查 AOG terminal 是否被真实字段支持，并区分 direct、inferred、missing 三种支持强度。

AOG 搜索逻辑位于 `src/tongworld_charter/aog_search.py`。当前已经支持 MCMC-style search，并且可以通过 `use_ai_town_score=True` 让搜索接受率直接使用真实字段 grounding 分数。这一点很关键，因为搜索不是先生成抽象条款再事后检查，而是在搜索过程中就偏向真实字段支持更强的条款结构。

## 三、当前支持的 AOG 核心槽位

当前 AOG 已经支持以下核心槽位。

Scope 类槽位包括 `role_set`、`scene_set`、`object_set`。它们分别回答“谁受规则约束”“在哪些场景中适用”“涉及哪些对象”。例如私人房间进入许可目标中，`scene_set` 会出现 `bedroom_1`、`bedroom_0`、`bedroom_2`，`object_set` 会出现 `door backed by resource_family:boundary_access_object`。

Trigger 类槽位包括 `event_trigger`、`time_trigger`、`state_trigger`。当前 AI-town demo 主要使用 `event_trigger`，例如 `MoveTo event: actor enters or acts inside AI-town scene parcelRoom`，表示角色进入或在某个真实房间内行动时触发规则检查。

Norm 类槽位包括 `required_action`、`forbidden_action`、`obligation`、`prohibition`、`mixed_norm`。例如快递站包裹交接目标中，`Deliver` 没有单一原语，但可以由 `MoveToObject`、`MoveToLocation`、`TakeObject`、`PutDownToLocation`、`ItemExchange` 等动作组合推断；`MoveTo` 和 `Interact` 则有更直接的动作支持。

Evidence 类槽位包括 `evidence_atom`、`multi_evidence_and`、`multi_evidence_or`。例如 `movement_log`、`room_presence_log`、`object_interaction_log`、`state_log`、`social_graph_log` 都可以作为证据原子进入 AOG。这里的 `room_presence_log` 是由房间位置和移动事件派生出来的证据通道，不是凭空添加的文档字段。

Procedure 类槽位包括 `exception`、`enforcement`、`appeal`。当前 AI-town AOG 默认优先使用儿童世界中更合理的恢复性程序：先复查状态和证据，再恢复对象或房间状态，而不是直接套用现实社会中的强制惩罚。

Parameter 类槽位包括 `trigger_parameter`、`enforcement_parameter`、`appeal_parameter` 和通用 `parameter`。它们用于表达窗口、阈值、可配置变量。当前实现已经把参数节点挂到对应逻辑父节点下面，而不是挂到 root 上。这使得参数具有结构归属，例如申诉窗口属于 appeal，重复违规阈值属于 enforcement。

## 四、价值向量和 CUV 的连接方式

当前 AOG 每张图都携带 `value_vector`。价值维度沿用原型中的五个维度：order、fairness、efficiency、autonomy、safety。原子目标的 preferred_values 会进入 AOG，并参与 value alignment 打分。

这使得 CUV 的 V0、V+、V++ 可以和 AOG 结构接起来。V0 通常对应基础生理、安全和状态稳定，例如取餐秩序、卫生间后洗手、卧室休息、阳台边界安全。V+ 通常对应共享资源、协作责任和同伴公平，例如包裹交接、玩具归还、器械轮用、走廊不阻塞。V++ 通常对应程序化权利、解释义务、同意和人格边界，例如私人房间进入许可、会议室发言轮次、办公室设备许可、活动室拍照同意。

在 AOG 中，价值不是一句额外解释，而是会影响条款结构选择。例如偏 safety 的目标会更重视边界、状态日志和例外处理；偏 fairness 的目标会更重视轮次、归还、共享资源可恢复性；偏 autonomy 和 V++ 的目标会更重视说明、同意、复查和程序。

## 五、真实 AI-town 字段如何进入 AOG

当前已经完成 AI-town 真实字段接入。原始数据位于 `data/ai_town/`，包括 ChildAction、npc_actions、composite_actions、entity_resources_with_captions、room_info_with_location 等文件。投影后的文件是 `data/ai_town_projection_v1.json`。

这个投影不会替换旧的 `world_model.json`，而是作为真实数据支持层。它把字段分为动作支持、场景支持、资源支持、observable 支持和 evidence 支持。后续 AOG 生成时，AI-town-derived generator 会从这个投影里读取真实字段，把它们生成到 AOG terminal。

当前系统已经可以处理 18 条 AI-town-native 原子目标，覆盖快递站、玩具房、餐厅、阅览室、卧室、厨房、卫生间、阳台/走廊、健身房、会议室、棋牌室、洗衣房、储物间、办公室、客厅、活动室等真实空间。批量 demo 结果显示，这 18 条目标都能生成 AI-town-grounded AOG，且 selected terminal 的 missing support 为 0。

可运行命令如下：

```bash
PYTHONPATH=src python3 examples/demo_ai_town_aog.py --all
```

输出会显示每条目标的 real grounding、total score、direct support、inferred support 和 missing support。

## 六、典型条款实例树形图已经生成

本阶段已经生成三张典型 AOG 树形实例图，放在 `docs/generated/` 目录下。需要强调：这些图不是流程框图，而是 selected AOG 的真实父子层级：ROOT → ClauseAND → Scope/Trigger/Norm/Evidence/Procedure → 候选组 → terminal。蓝色节点表示 AND，橙色节点表示 OR，绿色节点表示 terminal，紫色节点表示参数绑定。

第一张是 `aitown-g001-aog.svg`，对应 `AITOWN-G001 parcel_room_package_handoff`，中文主题是“快递站包裹交接 AOG 树”。它展示了一个任务交接型规则如何沿树结构展开：根节点下面是 ClauseAND，再分到 Scope、Trigger、Norm、Evidence、Procedure 五个子树，最终落到 parcelRoom、package、MoveTo、Interact、movement_log 等 terminal。这个例子说明 AOG 可以表达“行动链 + 交接责任 + 可追踪证据”。

第二张是 `aitown-g002-aog.svg`，对应 `AITOWN-G002 toy_room_shared_toy_return`，中文主题是“玩具房共享玩具归还 AOG 树”。它展示了共享资源类规则如何沿树结构展开：toyRoom 和 toy 进入 Scope 子树，TakeObject / Interact 进入 Norm 子树，object_interaction_log 和 room_presence_log 进入 Evidence 子树。这个例子说明 AOG 可以表达儿童世界里的公平与资源可恢复性，而不是照搬现实组织产权制度。

第三张是 `aitown-g005-aog.svg`，对应 `AITOWN-G005 private_room_entry_permission`，中文主题是“私人房间进入许可 AOG 树”。它展示了边界和隐私类规则如何沿树结构展开：bedroom 与 door 进入 Scope 子树，Speak 和 OpenDoor 进入 Norm 子树，room_presence_log、object_interaction_log、social_graph_log 进入 Evidence 子树，复查说明进入 Procedure 子树。这个例子说明 AOG 可以表达 V++ 层面的解释程序和人格边界。

同时生成了每张图的 JSON 摘要：`aitown-g001-aog-summary.json`、`aitown-g002-aog-summary.json`、`aitown-g005-aog-summary.json`。这些 JSON 记录了对应原子目标、AOG terminal、分数和真实字段支持说明，方便后续做 PPT 或报告。

索引文件为：`docs/generated/ai-town-aog-example-index.md`。

图和摘要可以通过下面命令重新生成。当前脚本会直接导出树形图，不再导出槽位流程图：

```bash
PYTHONPATH=src python3 examples/export_ai_town_aog_artifacts.py
```

## 七、当前交付物清单

代码原型已经包括：`src/tongworld_charter/charter_aog.py`、`src/tongworld_charter/aog_assembly.py`、`src/tongworld_charter/candidate_generators.py`、`src/tongworld_charter/aog_scoring.py`、`src/tongworld_charter/aog_search.py`、`src/tongworld_charter/ai_town_adapter.py`。

数据和样例已经包括：`data/ai_town_projection_v1.json`、`data/ai_town_atomic_goals_v1.json`。

demo 脚本已经包括：`examples/demo_ai_town_aog.py`、`examples/export_ai_town_aog_artifacts.py`、`examples/show_assembled_aog.py`、`examples/show_aog_scoring.py`、`examples/show_aog_search.py`、`examples/demo_full_pipeline.py`。

设计文档已经包括：`docs/design-docs/charter-aog-formulation.md`、`docs/design-docs/aog-assembly-layer.md`、`docs/design-docs/aog-scoring-layer.md`、`docs/design-docs/aog-search-layer.md`、`docs/design-docs/candidate-generator-layer.md`、`docs/design-docs/parameter-node-extension.md`、`docs/design-docs/mcmc-proposal-design.md`、`docs/design-docs/ai-town-grounded-aog-stage.md`，以及本文档。

典型图例已经包括：`docs/generated/aitown-g001-aog.svg`、`docs/generated/aitown-g002-aog.svg`、`docs/generated/aitown-g005-aog.svg`。

## 八、当前完成度判断

如果按 5/8-5/21 阶段目标评估，当前已经完成 AOG 原型的主体部分。AOG 表示代码原型已经可运行；核心槽位已经覆盖；参数节点已经能进入图结构；价值向量已经参与打分；AI-town 真实字段已经进入 AOG terminal；搜索也已经可以使用真实字段 grounding 分数；典型条款实例图已经生成三张。

因此，当前状态可以判断为：阶段原型已基本完成，接下来主要是精修和展示化，而不是从零搭建。

剩余工作主要有三类。第一，进一步优化图的视觉表达，让它更适合直接放进 PPT。第二，把 AOG 输出接到自然语言章程生成时，要保证 LLM 不丢失 terminal 的真实字段来源。第三，如果后续要做更强的算法部分，可以把 direct/inferred/missing 从人工权重升级为更正式的概率模型或 proposal prior。

## 九、给老师解释时的一句话版本

这一阶段的核心成果是：我们已经把“价值驱动的原子目标”转成了一个可执行、可举证、可搜索的章程 AOG。AOG 中的槽位不是手工随便写的，而是可以由 TongWorld / AI-town 的真实房间、动作、资源和证据字段填充；AOG 的结构还携带参数节点和价值向量，并能通过搜索选择更符合真实环境约束的章程结构。
