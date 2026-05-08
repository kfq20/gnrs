# AI 小镇真实字段进入 AOG 阶段说明

本文档说明当前如何把 AI 小镇真实字段接入 AOG 阶段。这个阶段的核心目标不是继续整理静态文档，而是让真实实现字段进入 AOG 的候选生成、图装配、打分和搜索接受率。换句话说，房间、动作、资源、状态、证据不再只是背景说明，而是会成为 AOG terminal，并影响 MCMC 搜索更偏向哪些章程结构。

当前链路如下：

```text
AI-town raw data
-> ai_town_projection_v1.json
-> AI-town-native atomic goals
-> AiTownDerivedGenerator
-> AOGAssembler
-> score_aog_with_ai_town
-> AOGSearch(include_ai_town=True, use_ai_town_score=True)
```

## 一、为什么这已经进入 AOG 阶段

前一阶段的重点是把 AI 小镇数据投影成动作、房间、资源、observable 和 evidence。AOG 阶段的重点是把这些真实字段变成图结构里的候选分支和 terminal。例如，`parcelRoom` 会进入 `scene_set`，`package backed by resource_family:exchange_delivery_object` 会进入 `object_set`，`MoveTo directly backed by MoveToLocation, MoveToObject, MoveToComponent, walk, walk_to` 会进入 `required_action`，`movement_log`、`object_interaction_log`、`room_presence_log` 会进入 `evidence_atom`。

这一步的意义是：后续搜索不再只是在抽象条款上移动，而是在真实房间、真实动作、真实对象和真实证据支持的候选空间里移动。

## 二、真实字段如何进入 AOG slot

当前新增的 `AiTownDerivedGenerator` 是一个 opt-in candidate generator。默认旧 MVP 不受影响。只有调用下面接口时才启用真实字段候选：

```python
generate_candidates(goal, world, include_ai_town=True, ai_town_projection=projection)
```

它会把 AI 小镇字段映射到 AOG slot：

```text
scene_set        <- room_info_with_location.json 中的 room_name / room_category / 中文房间名
object_set       <- entity_resources_with_captions.json 中的资源类型、owl、caption 和资源 family
required_action  <- ChildAction / npc_actions / composite_actions 支持的动作
forbidden_action <- ChildAction / npc_actions / composite_actions 支持的动作
event_trigger    <- 房间进入、动作序列开始、禁止动作发生前
evidence_atom     <- movement_log / room_presence_log / object_interaction_log / state_log / social_graph_log
evidence_policy  <- 多证据联合判断链
exception        <- 饥饿、疲劳、口渴、移动阻塞等 state_log 可解释例外
enforcement      <- 优先恢复对象或房间状态，再考虑更强制裁
appeal           <- 复查 movement_log、room_presence_log、object_interaction_log 和 Speak 解释
```

其中 `room_presence_log` 不是原始文件里的独立日志，而是由房间 boxes/location 与 MoveTo/position 事件派生出来的证据通道。它在 projection 中标记为 derivable，意思是当前静态数据支持这种证据类型，真正运行时还需要由位置事件流落地。

## 三、真实字段 grounding 分数

新增 `score_aog_with_ai_town`，它在原始 AOG score 外增加一层真实数据 grounding：

```text
Score_ai(c) = 0.78 * Score_base(c) + 0.22 * G_real(c; W_ai)
```

`G_real(c; W_ai)` 会检查 AOG terminal 是否被 AI 小镇真实字段支持，并分为三类：

```text
direct   = 真实数据直接支持。例如 MoveTo 有 MoveToLocation / MoveToObject / walk_to；toyRoom 有真实房间 boxes/location。
inferred = 可以由真实数据组合推断。例如 Deliver 没有单独原语，但可由 TakeObject + MoveTo + PutDownToLocation / ItemExchange 组合。
missing  = 当前数据无法支持。例如旧模板中的 contract_log、owner_log、patrol_report 在这批 AI-town 数据里仍然缺失。
```

一个关键修正是：AOG search 现在可以直接使用 AI-town grounding score 作为 MCMC 接受率的目标函数。也就是：

```python
AOGSearch(
    world,
    include_ai_town=True,
    ai_town_projection=projection,
    use_ai_town_score=True,
)
```

这样搜索阶段不是“先按抽象分数搜，搜完再复评”，而是会在接受/拒绝 proposal 时直接考虑真实字段支持度。

## 四、当前 AI-town-native 原子目标库

当前 `data/ai_town_atomic_goals_v1.json` 已从 5 条扩展到 18 条，覆盖快递站、玩具房、餐厅、阅览室、卧室、厨房、卫生间、阳台/走廊、健身房、会议室、棋牌室、洗衣房、储物间、办公室、客厅、活动室等真实空间。

这 18 条不是为了替代第一阶段的通用原子目标库，而是作为“真实 AI 小镇字段进入 AOG”的运行样例。它们的共同特点是：每条目标都绑定真实 room、真实 action 或 action 组合、真实 resource family、可派生 evidence，以及 CUV 的 V0 / V+ / V++ 价值层级。

当前目标清单如下：

```text
AITOWN-G001  parcel_room_package_handoff        快递站包裹交接
AITOWN-G002  toy_room_shared_toy_return         玩具房共享玩具归还
AITOWN-G003  dining_room_food_pickup_order      餐厅取餐秩序
AITOWN-G004  reading_room_quiet_use             阅览室安静使用
AITOWN-G005  private_room_entry_permission      私人房间进入许可
AITOWN-G006  kitchen_tool_permission_and_safety 厨房工具许可与安全
AITOWN-G007  bathroom_handwash_after_use        卫生间后洗手
AITOWN-G008  bedroom_rest_quiet_time            卧室休息安静时段
AITOWN-G009  balcony_boundary_safety            阳台/边界安全
AITOWN-G010  gym_equipment_turn_taking          健身房器械轮用
AITOWN-G011  meeting_room_speaker_turns         会议室发言轮次
AITOWN-G012  chess_room_game_material_return    棋牌室材料归还
AITOWN-G013  laundry_room_restore_after_use     洗衣房使用后恢复
AITOWN-G014  store_room_box_checkout            储物间箱子借取归还
AITOWN-G015  office_room_device_permission      办公室设备使用许可
AITOWN-G016  living_room_remote_fair_use        客厅遥控器公平使用
AITOWN-G017  porch_transition_no_blocking       走廊通行不阻塞
AITOWN-G018  activity_room_photo_consent        活动室拍照同意
```

## 五、例子：快递站包裹交接如何变成 AOG

以 `AITOWN-G001 parcel_room_package_handoff` 为例，原子目标输入是：

```text
scene_tags   = parcelRoom
objects      = package, parcelRoom
required_act = Deliver, MoveTo, Interact
observables  = room_presence, object_possession, position
evidence     = movement_log, object_interaction_log, room_presence_log
CUV level    = V+
```

启用 AI-town generator 后，AOG terminal 会出现：

```text
scene_set:
  parcelRoom

object_set:
  package backed by resource_family:exchange_delivery_object
  parcelRoom

event_trigger:
  MoveTo event: actor enters or acts inside AI-town scene parcelRoom
  rule is checked when AI-town action sequence starts: Deliver -> MoveTo -> Interact

required_action:
  Deliver inferred via MoveToObject, MoveToLocation, TakeObject, PutDownToLocation, ItemExchange, place, drop
  MoveTo directly backed by MoveToLocation, MoveToObject, MoveToComponent, walk, walk_to
  Interact directly backed by raw AI-town action

evidence_atom:
  movement_log
  object_interaction_log
  room_presence_log
  room_presence
  object_possession
  position
```

这里可以看到，AOG 已经在装配真实场景、真实资源、真实动作链和真实证据，而不是只装抽象规则句子。

## 六、例子：玩具房共享玩具归还

`AITOWN-G002 toy_room_shared_toy_return` 绑定真实房间 `toyRoom` 和真实资源 family `play_learning_resource`。它的目标是：玩具被拿走后必须归还，或者至少留下可见的新位置。对应的 AOG grounding 逻辑是：

```text
scene_set:
  toyRoom

object_set:
  toy backed by resource_family:play_learning_resource
  toyRoom

forbidden_action:
  TakeObject directly backed by raw AI-town action

evidence_atom:
  object_interaction_log
  room_presence_log
  object_possession
  room_presence
```

这条目标的价值层级是 V+。原因是它不是单纯保护某个孩子的物品，而是在维护共同游戏资源的公平性和可恢复性。

## 七、例子：私人房间进入许可

`AITOWN-G005 private_room_entry_permission` 绑定真实 bedroom 房间、door/boundary resource 和 OpenDoor/Speak 行为。它的目标不是模拟现实社会里的正式组织章程，而是面向通通这样的儿童主角，把“进入私人空间前需要说明或许可”变成可执行、可举证的世界规则。

对应的 AOG terminal 包括：

```text
scene_set:
  bedroom_1, bedroom_0, bedroom_2

object_set:
  door backed by resource_family:boundary_access_object
  bedroom

required_action:
  Speak directly backed by speak, Greet, Handshake, Comfort, GreetWithBow

forbidden_action:
  OpenDoor directly backed by raw AI-town action

evidence_atom:
  room_presence_log
  object_interaction_log
  social_graph_log
  room_presence
  object_state
  social_interaction_event
```

这条目标的价值层级是 V++，因为它把隐私、人格边界和解释程序制度化，而不是只解决某个即时效率问题。

## 八、当前 demo 如何运行

展示单条目标的完整 AOG 装配、打分和短搜索轨迹：

```bash
PYTHONPATH=src python3 examples/demo_ai_town_aog.py --goal AITOWN-G001 --steps 3
```

列出所有 AI-town-native 原子目标：

```bash
PYTHONPATH=src python3 examples/demo_ai_town_aog.py --list-goals
```

批量展示 18 条目标的真实字段 grounding 分数：

```bash
PYTHONPATH=src python3 examples/demo_ai_town_aog.py --all
```

当前批量 demo 的关键结果是：18 条目标都可以生成 AI-town-grounded AOG，且 selected AOG terminal 的 missing support 为 0。部分目标仍有 inferred support，这是正常的，因为例如 Deliver、room_presence_log、social_graph_log 不是单一原始字段，而是由动作序列、房间位置和社交动作组合派生。

## 九、当前技术边界

第一，`AiTownDerivedGenerator` 目前仍是启发式生成器。它根据 room/action/resource/evidence projection 生成候选，还没有用训练数据学习候选权重。

第二，`Score_ai(c) = 0.78 * Score_base(c) + 0.22 * G_real(c; W_ai)` 的权重仍是人工设定。后续可以把 direct/inferred/missing 转成更正式的 likelihood 或约束惩罚项。

第三，当前 AI-town raw data 仍缺少任务日志、契约日志、所有权日志和巡逻报告。因此旧模板里一些偏现实组织治理的证据通道不能直接落地。当前做法是在 AI-town-native 目标里优先使用可由真实字段支持的 evidence，例如 movement_log、room_presence_log、object_interaction_log、state_log 和 social_graph_log。

第四，当前自然语言章程生成还没有专门为 AI-town-native AOG 做风格约束。下一步如果进入“LLM 完善自然语言章程”，需要把通通视角、儿童世界、软性解释程序和可恢复性惩处一起写进 prompt/template。

## 十、下一步

下一步应继续做两件事。第一，把 AOG search 的 proposal 设计得更“真实字段敏感”，例如当某个候选会引入 missing evidence 时降低接受率，当某个候选能把 inferred support 提升为 direct support 时提高接受率。第二，把 AOG 输出接到自然语言章程生成阶段，但生成文本时必须保留 AOG terminal 的出处，避免 LLM 把真实字段改写成无法执行、无法举证的抽象话术。
