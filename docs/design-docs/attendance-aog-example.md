# 考勤条款的 AOG 实例图

这份文档不讲抽象定义，而是直接拿一个具体例子来说明：

> `确保餐厅成员按班次签到签退，不得无故缺岗`

如何被写成一个章程 AOG。

---

## 1. 先用人话说，这条规则到底在干什么

如果不用任何图结构术语，这条规则其实就是在说：

- 规则适用于餐厅组织里的 `waiter`、`cook`、`duty_manager`
- 当班次开始或结束时，规则被触发
- 成员必须签到、必须签退
- 成员不能找借口不签退就离岗
- 系统要用排班表、签到日志、签退日志、移动日志来判断
- 如果遇到医疗紧急情况或经理批准调班，可以例外
- 如果违规，先警告，再限制任务
- 如果成员觉得判错了，可以在 24 小时内申诉

这就是一条“完整章程条款”的直觉结构。

---

## 2. 这条规则为什么适合写成 AOG

因为它同时有两种结构：

### 2.1 必须同时存在的部分

这条规则必须同时有：

- 适用范围 `Scope`
- 触发条件 `Trigger`
- 规范主体 `NormBody`
- 证据策略 `EvidencePolicy`
- 程序部分 `Procedure`

这就是 `AND`。

### 2.2 可以有多种选择的部分

例如：

- trigger 可以选事件触发、时间触发、状态触发
- norm body 可以选 obligation、prohibition 或 mixed norm
- exception 可以有不同类型
- appeal 可以有不同复核路径

这就是 `OR`。

所以章程天然适合写成 And-Or Graph。

---

## 3. 这条考勤规则的 AOG 拆解

## 3.1 顶层结构

```text
ClauseRoot
  -> AND(
       Scope,
       Trigger,
       NormBody,
       EvidencePolicy,
       Procedure
     )
```

意思是：

一条完整的考勤规则，必须把这五块都说清楚。

---

## 3.2 Scope：这条规则管谁

这条规则的适用范围可以写成：

```text
Scope
  -> AND(RoleSet, SceneSet, ObjectSet)
```

具体实例：

- `RoleSet = {waiter, cook, duty_manager}`
- `SceneSet = {restaurant}`
- `ObjectSet = {shift, checkin_record, checkout_record}`

这意味着：

- 不是所有 TongWorld 成员都受这条规则约束
- 它主要针对餐厅值班相关角色
- 也只针对考勤相关对象

---

## 3.3 Trigger：规则什么时候启动

这条规则最自然的触发方式是：

```text
Trigger
  -> OR(EventTrigger, TimeTrigger, StateTrigger, MixedTrigger)
```

在这个例子里，我们选：

- `EventTrigger = scheduled shift begins`
- `EventTrigger = scheduled shift ends`

也可以理解成一个混合触发：

- 班次开始时检查签到
- 班次结束时检查签退

---

## 3.4 NormBody：规则要求什么行为

这里最合适的是 `MixedNorm`，因为同时有“必须做什么”和“不能做什么”。

```text
NormBody
  -> OR(Obligation, Prohibition, MixedNorm)
```

在这个例子里：

```text
MixedNorm
  -> AND(RequiredActionSet, ForbiddenActionSet)
```

具体内容：

- `RequiredActionSet`
  - `CheckIn`
  - `CheckOut`
- `ForbiddenActionSet`
  - `Speak false excuses and leave without CheckOut`

人话就是：

- 必须签到
- 必须签退
- 不能假装有理由然后直接离岗

---

## 3.5 EvidencePolicy：系统用什么来判断

证据策略不是简单列几个日志，而是说明“怎么用这些日志”。

这条规则可以写成：

```text
EvidencePolicy
  -> OR(SingleEvidence, MultiEvidenceAND, MultiEvidenceOR, HybridEvidence)
```

对考勤来说，最合理的是 `HybridEvidence` 或 `MultiEvidenceAND`。

因为单独一个日志不一定够。

一个比较自然的证据组合是：

- `shift_schedule`
- `checkin_log`
- `checkout_log`
- `movement_log`

直觉上：

- `shift_schedule` 说明你本来该不该上班
- `checkin_log` 说明你有没有签到
- `checkout_log` 说明你有没有签退
- `movement_log` 说明你是不是中途跑了

---

## 3.6 Procedure：如果有特殊情况或争议怎么办

程序部分写成：

```text
Procedure
  -> AND(ExceptionBranch, EnforcementBranch, AppealBranch)
```

### ExceptionBranch

这个分支说明：什么时候可以不按常规要求来。

例如：

- `medical emergency with state_log evidence`
- `manager-approved reassignment`

也就是：

- 真生病了，可以例外
- 经理批准调班，也可以例外

### EnforcementBranch

这个分支说明：违规后怎么处理。

例如：

- `warning on first violation`
- `task restriction on repeat violation`

这就是一个简单的 `tiered sanction`：

- 第一次先提醒
- 再犯再限制任务

### AppealBranch

这个分支说明：如果成员觉得判错了怎么办。

例如：

- `appeal to duty_manager within 24 hours`
- 更强一点还可以增加：`secondary review by organization committee`

---

## 4. 这条规则的完整 AOG 图

```mermaid
graph TD
    R[ClauseRoot: Attendance Rule] --> A[AND: Complete Clause]

    A --> S[Scope]
    A --> T[Trigger]
    A --> N[NormBody]
    A --> E[EvidencePolicy]
    A --> P[Procedure]

    S --> S1[AND: Scope Bundle]
    S1 --> S2[RoleSet: waiter cook duty_manager]
    S1 --> S3[SceneSet: restaurant]
    S1 --> S4[ObjectSet: shift checkin_record checkout_record]

    T --> T1[OR: Trigger Family]
    T1 --> T2[EventTrigger: shift begins]
    T1 --> T3[EventTrigger: shift ends]

    N --> N1[OR: Norm Family]
    N1 --> N2[MixedNorm]
    N2 --> N3[RequiredAction: CheckIn]
    N2 --> N4[RequiredAction: CheckOut]
    N2 --> N5[ForbiddenAction: leave without CheckOut using false excuse]

    E --> E1[OR: Evidence Strategy]
    E1 --> E2[HybridEvidence]
    E2 --> E3[EvidenceAtom: shift_schedule]
    E2 --> E4[EvidenceAtom: checkin_log]
    E2 --> E5[EvidenceAtom: checkout_log]
    E2 --> E6[EvidenceAtom: movement_log]

    P --> P1[AND: Procedure Bundle]
    P1 --> X[ExceptionBranch]
    P1 --> F[EnforcementBranch]
    P1 --> AP[AppealBranch]

    X --> X1[OR: Exception Family]
    X1 --> X2[Exception: medical emergency]
    X1 --> X3[Exception: manager-approved reassignment]

    F --> F1[OR: Enforcement Family]
    F1 --> F2[Warning on first violation]
    F1 --> F3[Task restriction on repeat violation]

    AP --> AP1[OR: Appeal Family]
    AP1 --> AP2[Appeal to duty_manager within 24h]
    AP1 --> AP3[Secondary committee review optional]
```

---

## 5. 用更直白的话解释这张图

你可以把它从上往下理解成：

### 第一步：先有一条“考勤规则”

这是 `ClauseRoot`。

### 第二步：为了让这条规则完整，它必须同时拆成五块

也就是：

- 管谁
- 什么时候触发
- 要求什么行为
- 用什么证据判
- 出问题时怎么处理

这就是顶层 `AND`。

### 第三步：每一块内部还要做选择

例如：

- Trigger 有不同形式，所以用 `OR`
- NormBody 有 obligation / prohibition / mixed，所以用 `OR`
- Exception 可以有多种类型，所以用 `OR`
- Appeal 也可能有不同复核路径，所以用 `OR`

### 第四步：最底部落到具体内容

比如：

- `CheckIn`
- `checkin_log`
- `medical emergency`
- `warning on first violation`

这些就是叶子节点，也就是最具体的制度内容。

---

## 6. 这张图对于后续算法有什么用

这不是只为了画图好看，它后面会直接影响搜索和生成。

### 6.1 候选生成

以后系统生成候选，不再是“直接写一整条章程”，而是：

- 给 `Trigger` 生成几个候选
- 给 `EvidencePolicy` 生成几个候选
- 给 `ExceptionBranch` 生成几个候选
- 给 `EnforcementBranch` 生成几个候选

### 6.2 搜索

以后搜索时，可以改的是图上的局部结构：

- 把 `WarningOnly` 换成 `TieredSanction`
- 给 `ExceptionBranch` 增加一种例外
- 把 Evidence 策略从 `SingleEvidence` 换成 `HybridEvidence`
- 把 appeal 从 `manager review` 换成 `committee review`

### 6.3 约束检查

以后 constraint 也可以直接落在图上：

- 如果有惩罚分支，就必须有 `AppealBranch`
- 如果是高风险 duty，就必须有 `ExceptionBranch`
- 所有 `EvidenceAtom` 必须来自 TongWorld world model
- 所有 `ActionNode` 必须映射到 TongWorld action primitives

所以图结构是后续算法的工作对象，不只是展示对象。

---

## 7. 你现在可以怎么理解 AOG

如果用一句最简单的话说：

> AOG 就是把一条章程拆成“哪些部分必须同时存在”和“哪些地方可以有不同制度选择”的结构图。

对于考勤规则来说：

- 必须同时有范围、触发、规范、证据、程序
- 但每一部分又可以有不同的设计方案

这个就是为什么我们觉得 AOG 很适合章程建模。

---

## 8. 一句话总结

> 这条“考勤条款”的 AOG，本质上是在表达：一条完整制度规则不是一句话，而是一个由适用范围、触发条件、义务/禁止、证据策略、例外机制、处罚机制和申诉机制共同组成的组合结构。
