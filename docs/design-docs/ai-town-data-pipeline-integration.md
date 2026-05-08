# AI 小镇真实数据接入 TongWorld 章程生成 Pipeline 方案

本文档说明 `/data/ai_town` 这批真实实现数据如何接入后续章程生成 pipeline。核心判断是：这批数据不能简单替换 `world_model.json`，而应该先作为一个只读的真实世界投影层，帮助系统区分哪些目标、约束、AOG 候选和条款是真的有实现支撑，哪些仍然只是抽象设定。

目前已经新增 `src/tongworld_charter/ai_town_adapter.py`，并生成 `data/ai_town_projection_v1.json`。它不会改变现有 MVP 运行链路，但会把 AI 小镇数据整理成后续可消费的结构。

## 一、这批数据的真实含义

`ai_town` 目录下共有五类数据。

第一类是 `ChildAction.json`，包含 `286` 条儿童角色动作定义。它给出了 TongSim/TongWorld 实际可调用或可播放的动作原语，例如 `MoveToLocation`、`MoveToObject`、`Interact`、`TakeObject`、`OpenDoor`、`CloseDoor`、`EatOrDrink`、`PourWater`、`ReadBook`、`SleepDown` 等。这一层是后续判断规则是否可执行的关键依据。

第二类是 `npc_actions.json`，包含 `37` 个更高层的 NPC 动作名，例如 `walk_to`、`pick_up`、`place`、`drop`、`speak`、`eat`、`drink`、`read`、`sleep_on`、`wash_hand` 等。这一层更接近自然语言规划器会使用的动作词，适合做 action alias。

第三类是 `composite_actions.json`，包含 `16` 个复合动作，例如 `Greet`、`Handshake`、`Comfort`、`InspectSurroundings`、`ItemExchange`、`TakePhoto` 等。每个复合动作会展开成若干 animation 或 child action。它对后续 AOG 很重要，因为它天然对应“行为组合”而不是单一动作。

第四类是 `entity_resources_with_captions.json`，包含 `3285` 个实体资源。每个资源有 `Type`、`owl`、`FoodCategory`、`HungryValue`、`ThirstyValue`、`SleepyValue`、`BoredomValue`、`AssetValue`、颜色、形状和中文 caption。这一层是对象词表，也是 CUV 中 V0 类目标的重要来源，因为食物、水、睡眠、娱乐、工具、包裹、门、墙、围栏等对象都能产生治理需求。

第五类是 `room_info_with_location.json`，包含 `38` 个真实房间或空间，包括快递站、阅览室、活动室、会议室、教室、幼儿园餐厅、幼儿园厨房、办公室、玩具房、别墅客厅、卧室、阳台、车库、健身房等。每个房间带有 room category、level name、bounding boxes 和 location。这一层是位置、到场、边界、场景 grounding 的关键。

## 二、为什么不能直接替换现有 world_model.json

现有 pipeline 使用的是抽象世界模型：

```text
W = (R, A, O, E, S)
```

其中 `A` 是动作集合，`O` 是可观测量，`E` 是证据通道，`S` 是场景集合。这个模型目前服务于已有 24 条原子目标，例如 farm、shop、restaurant、territory_border 等场景。

AI 小镇数据则更接近真实实现层。它有儿童动作、空间坐标、资源蓝图、房间边界，但缺少一些制度层字段，例如 `owner_log`、`contract_log`、`task_log`、`shift_schedule`、`patrol_report`。这说明它不是现有抽象模型的同构替代品，而是一个更底层的实现证据层。

因此接入方式应当是：

```text
AI-town raw data D
-> projection Ψ(D)
-> AI-town-backed world support layer W_ai
-> 更新目标生成、环境约束、AOG 候选、评分与搜索
```

而不是：

```text
AI-town raw data
-> 直接覆盖 world_model.json
```

直接覆盖会导致已有 demo 中的 farm、shop、contract、patrol 等概念突然失去支撑，从而让系统误以为 pipeline 坏了。更合理的做法是先用 projection 层标注“直接支持、推断支持、缺失支持”。

## 三、动作层如何接入

当前 adapter 已经把现有 MVP 的 12 个 canonical actions 与 AI 小镇真实动作做了对照。

`MoveTo` 是直接支持的。AI 小镇中有 `MoveToLocation`、`MoveToObject`、`MoveToComponent`，NPC 层也有 `walk` 和 `walk_to`。这意味着位置、到场、巡走、进入房间等规则可以真正 grounded。

`Interact` 是直接支持的。AI 小镇有 `Interact`、`OpenDoor`、`CloseDoor`、`TakeObject`、`PutDownToLocation`，NPC 层有 `pick_up`、`place`、`drop`。这对物品使用、拿取、放下、开关门、设备交互非常关键。

`Speak` 是直接支持的。NPC 层有 `speak`，复合动作有 `Greet`、`Handshake`、`Comfort`、`GreetWithBow`。这说明通报、说明、安慰、打招呼等社交性规则可以接入真实行为。

`Trade` 是直接或半直接支持的。复合动作 `ItemExchange` 表示物品交换，底层有 `TakeObject`、`HandRelease`、`HandBack` 等动作。但目前还没有价格、支付、契约状态，所以它只能支持“交换行为”，不能完整支持“交易制度”。

`Craft` 是部分支持的。AI 小镇有 `SliceFood`、`TrySlicingFood`、`PourWater`、`cut`、`pour` 等动作，适合支持食物准备、厨房协作类目标，但还不能表示完整生产流程。

`Deliver` 是推断支持的。真实数据里有快递站和包裹类对象，也有拿取、移动、放下、交换动作，但没有名为 `Deliver` 的原语。因此递送可以被建模为：

```text
TakeObject -> MoveToLocation / MoveToObject -> PutDownToLocation / ItemExchange
```

这对后续 pipeline 很有用，因为它说明“递送规则”可以执行，但需要在 AOG 中展开成复合动作，而不是直接写一个抽象 `Deliver`。

`CheckIn` 和 `CheckOut` 是推断支持的。真实数据没有签到动作，但有房间位置框、角色移动和 room presence 可推导。因此到岗类规则可以从“是否在指定时间进入指定房间”推导出 check-in/check-out。

`Patrol` 是推断支持的。真实数据没有巡逻原语，但可以由 `walk`、`walk_to`、`InspectSurroundings`、`LookAtLocationWithDuration` 组合出来。

`Harvest` 是弱推断支持的。真实数据有食物、蔬果和拿取动作，但没有农田、作物归属、采摘状态，所以不能直接支撑原先 farm 场景里的采摘规则。

`SignContract` 和 `PublishTask` 当前缺失。AI 小镇这批数据没有契约、任务发布、任务状态等制度层日志。因此后续如果要做任务/契约类章程，需要额外引入任务系统数据或模拟日志。

## 四、场景层如何接入

现有 MVP 的场景包括 `restaurant`、`farm`、`shop`、`public_square`、`territory_border`。AI 小镇真实场景则更偏向幼儿园、别墅、社区中心和快递站。

因此场景接入要做一次迁移，而不是硬套旧词表。

`restaurant` 只能部分对应真实数据中的幼儿园餐厅、幼儿园厨房、别墅餐厅。这些空间可以支持“用餐、厨房协作、餐厅服务”类目标，但不能完整支持商业餐厅组织。

`farm` 在这批数据中缺失。虽然有蔬果、食物、植物、篮子等对象，但没有农田、作物地块、灌溉系统、农夫角色或 crop ownership。因此第一阶段里 farm 类原子目标在 AI 小镇实现中需要降级或改写。

`shop` 只有对象级支持，例如现金收银机、包裹、篮子、盒子等，但没有明确商铺房间和支付/交易状态。因此 shop 不能直接作为真实场景，只能作为“交易对象和设备”的弱支撑。

`public_square` 可以部分对应幼儿园大厅、活动室、会议室、阅览室、别墅客厅等公共或共享空间。这一类最适合扩展公共秩序、共享活动、冲突调解、通知说明类目标。

`territory_border` 只有对象/空间边界支持，例如门、墙、窗、阳台、走廊、围栏类资源，但没有明确产权边界图。因此它可以支持“进入/离开/开关门/边界访问”规则，但不能直接支持“领地边界产权”。

这带来一个关键结论：后续阶段不应该只把旧的 24 条目标搬进 AI 小镇，而要构建一批 AI-town-native 原子目标。例如快递站包裹交接、幼儿园餐厅取餐排队、玩具房共享玩具归还、阅览室安静阅读、厨房用具使用、卧室/卫生间进入边界、活动室冲突调解等。

## 五、对象和 CUV 如何接入

`entity_resources_with_captions.json` 对 CUV 价值驱动非常关键，因为它提供了对象的 affordance。

食物类对象可以直接接 V0。凡是 `FoodCategory != None` 或 `HungryValue > 0` 的对象，都说明这个对象能影响饥饿/生存/基础需求。它可以生成“食物拿取、共享、优先分配、餐厅秩序”类目标。

水和饮品类对象也可以接 V0。`ThirstyValue > 0` 或 water/drink/coffee/cup 等类型，可以生成“饮水机使用、杯子归还、饮品分配”类目标。

床、沙发、枕头等对象可以接 V0/V+。它们有 `SleepyValue` 或休息功能，可生成“休息空间不打扰、床位使用、疲劳例外”类目标。

玩具、书、电视、游戏等对象可以接 V+。它们往往有 `BoredomValue`，说明它们服务于成长、学习、娱乐和合作关系。它们可以生成“共享玩具、阅读秩序、活动室轮流使用”类目标。

包裹、箱子、篮子、收银机等对象可以接 V+/V++。它们天然引出交接、领取、保管、交换、确认和复核问题。

门、墙、窗、阳台、走廊、围栏等对象可以接 V+/V++。它们支持进入边界、隐私、危险区域、访问许可和复核程序。

因此从 CUV 到原子目标的公式可以改得更真实：

```text
z = (scene, actors, object_affordance, action_primitives, risk, value_level)
g = Φ(z, W_ai)
```

其中 `object_affordance` 不再是手写假设，而是来自真实资源字段，例如 `HungryValue`、`ThirstyValue`、`SleepyValue`、`BoredomValue`、`Type`、`owl` 和 caption。

## 六、observable 和 evidence 如何接入

AI 小镇数据能强化的不是所有证据，而是几类非常具体的证据。

`position` 可以直接由房间 bounding boxes 和角色移动推导。它是到场、进入边界、巡走、使用空间类规则的核心证据。

`room_presence` 可以由角色位置和房间 box 判断。如果运行时能记录时间戳，就可以派生 `checkin_log` 和 `checkout_log`。

`object_possession` 可以由 `TakeObject`、`PutDownToLocation`、`HandRelease`、`pick_up`、`place`、`drop` 推断。它可以支撑包裹交接、玩具归还、工具借用、食物拿取等规则。

`object_state` 可以由 `OpenDoor`、`CloseDoor`、`Interact`、`switch_on`、`switch_off` 推断。它适合支撑门禁、设备使用和安全规则。

`need_state_delta` 可以由资源的 Hungry/Thirsty/Sleepy/Boredom 值推断。它能把 CUV 的 V0/V+ 目标和真实对象连接起来。

目前仍然缺失的是 `owner_log`、`contract_log`、`task_log` 和 `patrol_report`。这些不是不能做，而是不能从当前五个文件直接获得。后续如果要继续走任务履约、产权裁决、巡逻复核，就需要引入运行时事件日志、角色身份日志、任务系统或所有权系统。

## 七、接入后 pipeline 应该怎么改

第一步，原子目标库要增加 AI-town-native 目标。现有 24 条目标仍然有方法论价值，但真实数据表明 farm/shop/contract/patrol 不是当前 AI 小镇最强支撑点。下一批目标应该从房间、对象、动作中生成，例如“快递站包裹交接确认”“玩具房共享玩具归还”“幼儿园厨房用具使用”“阅览室安静阅读”“卧室/卫生间进入边界”“活动室冲突先说明”等。

第二步，环境约束模型要从抽象五元组升级为带来源标注的五元组：

```text
W_ai = (R, A, O, E, S, X, M)
```

其中 `X` 是真实对象资源集合，`M` 是从抽象词到真实实现字段的 mapping。每个动作、证据和场景都应有 support status：

```text
support(x) ∈ {direct, inferred, missing}
```

第三步，candidate generator 要新增 `AiTownDerivedGenerator`。它不替代现有 `RuleBasedGenerator` 和 `WorldDerivedGenerator`，而是额外产生真实数据候选。例如对包裹交接目标，它可以产生：

```text
Trigger: actor enters parcelRoom and takes package
NormBody: TakeObject + MoveToLocation + PutDownToLocation / ItemExchange
Evidence: room_presence_log + object_interaction_log + movement_log
Procedure: if dispute remains, use TakePhoto or Speak as review support
```

第四步，AOG scoring 要增加 real-data grounding 分数。现在的 `world_grounding` 主要检查字符串是否在 `world_model.json` 中。接入 AI 小镇后，应进一步区分直接支持、推断支持和缺失支持：

```text
G_real(c; W_ai) =
  mean(1.0 for direct support,
       0.6 for inferred support,
       0.0 for missing support)
```

总分可以扩展为：

```text
Score'(c) = Score(c) + λ_real * G_real(c; W_ai) - λ_missing * Missing(c; W_ai)
```

这样 MCMC 搜索会自然偏向真实可执行、可观察、可举证的结构。

第五步，MCMC proposal 要利用缺失信息。比如如果发现 `contract_log` 缺失，就不要过度生成契约型条款；如果发现 `room_presence_log` 可派生，就可以优先生成空间到场、进入边界、归还物品类条款。

第六步，LLM 自然语言条款生成要使用真实场景名。最终条款不应该总是写 farm、shop、restaurant，而应能写成“在快递站领取包裹时”“在幼儿园餐厅取餐时”“在玩具房使用共享玩具后”“进入他人卧室或卫生间前”等。

## 八、当前已经落地的文件

当前已经新增以下文件：

```text
src/tongworld_charter/ai_town_adapter.py
examples/show_ai_town_projection.py
tests/test_ai_town_adapter.py
data/ai_town_projection_v1.json
```

其中 `ai_town_adapter.py` 负责读取真实数据并构造 projection；`show_ai_town_projection.py` 可以输出摘要并生成 JSON；`test_ai_town_adapter.py` 锁住真实数据数量、动作支持、场景/资源/evidence 投影和现有 world model 的兼容性；`ai_town_projection_v1.json` 是后续 pipeline 可以直接读取的 projection 结果。

运行方式：

```bash
PYTHONPATH=src python3 examples/show_ai_town_projection.py
PYTHONPATH=src python3 examples/show_ai_town_projection.py --write
PYTHONPATH=src python3 -m unittest tests.test_ai_town_adapter
```

## 九、阶段性结论

这批 AI 小镇数据对项目非常重要，因为它把我们前两阶段的抽象 schema 拉回到真实实现层。它证明后续系统不能只做“文档上的章程生成”，而要判断每条规则是否有真实动作、真实空间、真实对象和真实证据支撑。

更具体地说，它会改变后续 pipeline 的重点。第一，原子目标生成要从真实场景和对象 affordance 出发。第二，环境约束要从抽象词表升级为带 support status 的真实投影。第三，AOG 候选不能只靠模板，还要能从动作、房间、对象和证据里生成。第四，评分和 MCMC 搜索要惩罚那些真实数据中缺失的制度结构。第五，最终条款表达要用 AI 小镇中真实存在的空间和对象。

因此，下一个阶段可以定义为：

```text
AI 小镇真实世界 grounding 阶段
目标：把真实实现数据接入原子目标生成、环境约束、AOG 候选、评分和搜索。
交付：AI-town projection、真实数据支持度矩阵、AI-town-native 原子目标扩展、real-data grounding scoring、至少一个端到端 demo。
```
