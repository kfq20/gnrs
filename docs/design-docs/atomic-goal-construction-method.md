# 原子管理目标构建方法

## 一句话

**写一条原子管理目标 = 锁定一个 TongWorld 场景里反复出现的最小治理问题,并把它结构化成可投影到运行时的 12 元组。**

不是穷尽所有目标,而是建立一套**可重复使用**的构建流程,保证每次扩库都按同样准则。

## 什么是"原子管理目标"

> **最小可制度化治理单元**:一个能单独成条、能落到具体场景、能进一步生成章程条款的治理问题。

**例(好)**:共享服务开始前,成员需到岗签到,否则责任不清。
**反例(坏)**:提高组织纪律。 ← 没场景、没张力、不可制度化。

判断一条目标"原子不原子",问三件事:
1. **能不能定位到一个场景**?(如不能 → 重写)
2. **能不能说清如果没规则会出什么问题**?(如不能 → 重写)
3. **是否只针对一个治理问题**?(如同时治多个 → 拆)

## 五步构建法

每一步只问一个问题、给一个输出、配一个例子。
**走完五步,产出一条候选目标**;再用末尾两个自检过一遍。

### 第 1 步:选场景家族

> **问**:这个治理问题出现在哪类 TongWorld 场景里?

参考 `atomic-goal-scene-taxonomy.md` 的判别表。
**输出**:`scene_family`(7 选 1)+ 至少一个 `scene_tag`(如 `restaurant / farm / shop / public_square / territory_border`)。

**例**:成员路过围栏作物可能直接采走 → `ownership_and_boundary`,`scene_tags = [farm, territory_border]`。

### 第 2 步:写一句具体情境

> **问**:这个治理压力具体发生在什么样的一句话里?

要求**一句话、可观察、有主语和动作**。

**输出**:`situation`。

**好的例子**:
- 共享服务开始前,成员可能迟到或未签到。
- 成员经过围栏作物时,不先确认 `owner` 就直接 `Harvest`。

**坏的例子**:
- 提高纪律。 ← 没主语、没动作、不可观察。
- 促进公平。 ← 抽象口号。

### 第 3 步:判 CUV 价值层级

> **问**:如果没有这条规则,**首先**受损的是哪一层?

**输出**:`cuv_value_level`(三选一)+ `cuv_value_reason`(一句话)+ 可选 `cuv_secondary_levels`。

| 首先受损的是... | 价值层 |
| --- | --- |
| 某个个体的生存、安全、基本资源(食物、健康、人身) | `V0` |
| 两个或多个成员之间的责任、承诺、边界、协作 | `V+` |
| 整个群体的秩序、复核机制、治理流程稳定性 | `V++` |

**注意**:`V0/V+/V++` 是**价值空间层级**,不是"当前/目标/理想状态"。
它回答的是"**这个目标为什么会被优先制度化**"。

**例**:未经许可采摘他人作物 → 首先受损的是被采者的食物资源 → `V0`,次级 `V+, V++`。

> 配套理论材料(深入读时参考):
> - `AGI/通用人工智能——标准、评级、测试与架构.pdf`
> - `AGI/AGI formalism in CUV-space.pdf`

### 第 4 步:写治理需求

> **问**:为了消除这个张力,需要什么样的稳定义务、禁止或程序?

**输出**:
- `risk_or_tension`:如果没规则,会反复出什么事(如"责任不清 / 作物受损 / 争议升级 / 契约不明 / 复核困难")
- `intent`:这条目标想达到什么(动词开头的一句话)
- `charter_target`:对应的章程指向(后续会落成 `Scope/Trigger/NormBody/...`)

**原则**:一条原子目标只对应一个最小治理问题。**不要把多个治理问题揉成一条**。

**例**:
- `risk_or_tension`: 受保护作物被当作捷径采走,引发重复冲突
- `intent`: 防止未经许可采摘他人受保护作物
- `charter_target`: 对有明确归属的作物建立"先许可、后采摘"规则

### 第 5 步:补齐运行时兼容字段

回到当前运行时 `AtomicGoal` 结构,补齐:

- `goal_id` / `name` / `category` / `organization_type`
- `scene_tags` / `roles` / `objects` / `preferred_values`
- 可选: `required_actions / forbidden_actions / required_observables / required_evidence`

**原则**:**优先使用 world model 已有词汇**(见 `data/world_model.json`)。
如果出现 world model 里没有的角色/动作/证据,要么换近义词、要么把这条标记为"未来候选",不进入当前正式样例。

**例**:
- `category`: `property`
- `organization_type`: `farm_org`
- `roles`: `farmer`, `organization_member`, `patrol_member`
- `objects`: `fenced_land`, `crop`, `owner_tag`
- `forbidden_actions`: `Harvest`(未授权情形)
- `required_observables`: `owner`, `position`
- `required_evidence`: `owner_log`, `patrol_report`

## 两个自检

写完五步,过两个检查再入库。

### 自检 A:通通视角合理性

- 这条目标像 TongWorld 中**自然会长出来的规则需求**吗?
- 通通或其同伴能**自然感知和理解**它吗?
- 它像**世界内部规则**,还是**外部强塞进来的成人制度**?

任何一项不通过 → 重写 `situation` / `risk_or_tension` / `charter_target`。

### 自检 B:运行时投影

- 能投影回当前 `AtomicGoal` 结构吗?
- 是否依赖 world model 中**不存在**的角色 / 动作 / 证据 / 场景?
- 扩展字段是否仅停留在文档层(不影响代码链路)?

不通过 → 要么调整词汇兼容,要么标记为未来候选。

## 四种常见坏味道

构建过程中容易掉进的陷阱,**每出现一次就重写**。

### 坏味道 1:口号化
"维护社会公平" / "提高组织纪律"
→ 没场景、没张力、无法接环境约束。

### 坏味道 2:多目标揉合
"确保巡逻、解决纠纷并制止偷窃"
→ 巡逻、复核、产权三个治理问题混在一条,不再"原子",拆开。

### 坏味道 3:照搬成人制度
"员工需提前 48 小时向 HR 提交请假单"
→ 不是 TongWorld 自然长出来的规则,与通通视角不匹配。

### 坏味道 4:不可举证
"成员应真诚"
→ 抽象,没有可观察对象,没有证据通道支持。

## 完整示例:从场景到结构化目标

**原始场景描述**:
> 在领地边界附近,围栏内的作物很容易被采摘。如果没有明确归属与程序,路过成员可能直接采走。

| 步骤 | 输出 |
| --- | --- |
| 1. 场景家族 | `ownership_and_boundary`,`scene_tags = [farm, territory_border]` |
| 2. 具体情境 | 成员经过围栏作物时,不先确认 `owner` 就直接 `Harvest` |
| 3. CUV 层级 | `V0`(首先受损的是被采者的食物资源);次级 `V+, V++` |
| 4. 治理需求 | `intent`: 防止未经许可采摘他人受保护作物;`charter_target`: 先许可、后采摘 |
| 5. 运行时字段 | `category=property`, `organization_type=farm_org`, `roles=[farmer, organization_member, patrol_member]`, `forbidden_actions=[Harvest]`, `required_observables=[owner, position]`, `required_evidence=[owner_log, patrol_report]` |
| 自检 A | ✓ TongWorld 内部自然规则 |
| 自检 B | ✓ 全部词汇均在 world model 内 |

→ 入库,成为正式样例之一。

## 入库门槛

每一条正式样例至少明确以下字段:

- `scene_family`
- `cuv_value_level` / `cuv_value_reason`
- `protagonist_anchor`(可由"通通视角"推得)
- `risk_or_tension`
- `charter_target`
- 足够的运行时兼容字段(`roles / objects / preferred_values` 至少齐全)

## 质量判断标准

一条原子管理目标算"写好了",当且仅当:

1. 能说清楚**在哪个场景**出现
2. 能说清楚**主要风险**是什么
3. 能说清楚**为什么需要被制度化**(CUV 层 + 理由)
4. 能说清楚**后续要落成什么章程约束**
5. 能**投影到运行时结构**而不破坏现有链路
