# 原子管理目标场景分类法

## 一句话

**先按"治理问题在哪类世界场景里浮现",再谈别的。**
一级分类是 `scene_family`,共 7 个家族。

## 为什么按场景分,而不是按治理意图分

如果一级分类是"纪律 / 公平 / 秩序 / 执行"这种治理意图:

- 不同世界情境下的问题会被混到一起(餐厅迟到和巡逻缺席都进"纪律")
- 难以从 TongWorld world state 里抽目标——意图不在 world state 里,场景在
- 后续接环境约束模型时找不到落脚点——`Trigger` 要挂在场景或动作上,不挂在意图上

按场景分则:

- 直接对应 `scenes` 词汇 (`restaurant / farm / shop / public_square / territory_border`)
- 直接对应 world model 里的角色、动作、证据
- 一条目标归到哪个家族,就基本知道它的章程要素该挂哪些环境元素

## 怎么用:一张判别表

拿到一条候选原子目标,问"它的**核心张力**是什么":

| 核心张力 | 场景家族 |
| --- | --- |
| 谁在岗、何时到岗、如何交接 | `service_coordination` |
| 生产过程的连续性、工具/资源使用 | `production_and_cultivation` |
| 任务已经接了,但完成或交付出问题 | `delivery_and_fulfillment` |
| 承诺/契约本身是否清楚、是否有记录 | `exchange_and_commitment` |
| 谁能取用、进入、采摘、占有 | `ownership_and_boundary` |
| 谁来观察、上报、维护公共秩序 | `public_order_and_patrol` |
| 争议如何进入组织化处理流程 | `organization_and_dispute` |

**只允许选一个家族**。如果觉得两个都对,大概率是这条目标不够"原子",要拆开。

## 7 个场景家族

每个家族给一行定义、一个 TongWorld 实例、一句"如果撞到边界怎么办"。

### 1. `service_coordination`
**核心**:多人共享服务岗位的到岗、离岗、交接。
**例**:餐厅服务员排班开始前需 `CheckIn`,离岗前需 `CheckOut`。
**边界**:如果重点是"任务接了完不成",归 `delivery_and_fulfillment`。

### 2. `production_and_cultivation`
**核心**:种植、浇水、工具使用、加工等生产过程的连续性与资源投入。
**例**:农场轮流浇水任务,共享水源的使用顺序。
**边界**:如果重点是"产出物的归属",归 `ownership_and_boundary`。

### 3. `delivery_and_fulfillment`
**核心**:任务/订单已经成立,完成过程不透明或失败。
**例**:配送员接了订单但延期未送达,需说明原因。
**边界**:如果争议在"接单前承诺是否清楚",归 `exchange_and_commitment`。

### 4. `exchange_and_commitment`
**核心**:交易、契约、支付等承诺关系本身的清晰度。
**例**:高价值交易需先 `SignContract`,留下 `contract_log`。
**边界**:如果承诺已成立、问题转向是否履约,归 `delivery_and_fulfillment`。

### 5. `ownership_and_boundary`
**核心**:对象/区域的归属与访问边界。
**例**:`Harvest` 他人作物前需先确认 `owner` 标记。
**边界**:如果重点是争议发生后如何复核,归 `organization_and_dispute`。

### 6. `public_order_and_patrol`
**核心**:巡逻、异常发现、公共空间观察机制。
**例**:`patrol_member` 按时巡逻并维护 `patrol_report`。
**边界**:如果重点是个体的归属争议本身,归 `ownership_and_boundary`。

### 7. `organization_and_dispute`
**核心**:复核、申诉、证据保留、组织介入的程序性治理。
**例**:疑似偷采事件需先由 `patrol_member` 复核,留 `patrol_report` + `owner_log`。
**边界**:如果问题还停留在"个体是否越界",归 `ownership_and_boundary`。

## 场景分类与 CUV 价值层的关系

二者**不互相替代**,各管一件事:

- `scene_family` 回答:**治理问题从哪里来**
- `cuv_value_level` 回答:**为什么这个问题会被优先制度化**

同一个家族里可以产生不同价值层的目标。例如 `ownership_and_boundary` 既可能产生:
- `V0` 目标:保护生存性食物资源
- `V+` 目标:强调采摘前先许可
- `V++` 目标:进入群体复核流程

## 与运行时 `category` 的兼容映射

当前运行时仍用 `category` 字段。临时映射(不是最终本体):

| 场景家族 | 常见运行时 `category` |
| --- | --- |
| `service_coordination` | `attendance` |
| `production_and_cultivation` | `property` 或 `task_execution` |
| `delivery_and_fulfillment` | `task_execution` |
| `exchange_and_commitment` | `task_execution` |
| `ownership_and_boundary` | `property` |
| `public_order_and_patrol` | `attendance` 或 `task_execution` |
| `organization_and_dispute` | `task_execution` 或 `property` |

真正的一阶分类仍然是 `scene_family`。

## 通通视角自检

在把候选目标归入一个家族前,问三个问题:

1. 通通能否自然处于或观察到这个场景?
2. 这条规则像 TongWorld 内部长出来的,还是从成人制度直接搬来的?
3. 这条目标是在调节共享世界生活,还是只是抽象管理?

任何一个答不上来,先重写情境,再分类。

## 二级母题(轻量提示)

每个家族内部还有一些反复出现的母题,当前阶段不强制使用,仅作扩库参考:

- 到岗 / 轮班 / 交接
- 履约 / 延期 / 重协商
- 边界 / 许可 / 归属
- 证据 / 复核 / 申诉
