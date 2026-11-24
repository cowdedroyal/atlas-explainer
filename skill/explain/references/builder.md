# 制卡指南：用活体数据舞台（`record` / `list` + `split`）真演设计

> **铁律**：画面必须让人**亲眼看见真实数据（字段值、列表条目、调用栈）是怎么分裂、崩溃、被原地改写或追加的**。
> 如果遮住文字只看图，只看到几个写着抽象名词的空框和一个小标签乱跳——**直接判废**！

## 一、核心舞台组件：活体数据原语（`<ex-scene>`）

写进 `<card-dir>/media/scenes/<name>.yaml`，运行 `codeatlas card bake <card-dir>` 自动算坐标，**永不重叠、画布方正大字**。

### 1. 优先用 `layout: split`（左右对照大舞台，强烈推荐！）

- 左半边放 **`side: left`**（朴素写法怎么撞墙，用红色 `tone: del`）；
- 右半边放 **`side: right`**（本项目设计怎么化解，用绿/强调色 `tone: ok` / `accent`）；
- 画布自动控制在约 `740×360` 左右，阅读框里字体饱满清晰（告别 `1135×248` 扁长条！）。
- 其他可选布局：`layout: flow`（串联数据变形）、`layout: layers`（蓝图分层）、`layout: grid`（矩阵/表格）。

### 2. 必用两大活体数据节点（每张 `dec-*` 卡至少用 1 个！）

| `kind` | 长什么样 | 适合演什么 | 怎么在 step 里演变化 |
|---|---|---|---|
| **`record`** | 带标题栏的键值状态卡（左列 key、右列 value，行背景可单独变红/绿/黄） | 内存状态对象、JSON 载荷、配置、指针切换 | 用 **`patch: {节点id: {字段名: "新值"}}`**（默认自动绿底高亮！也可写 `{v: "新值", tone: "warn"}`） |
| **`list`** | 带标题栏的有序条目盒（每行一条真实消息/栈帧/任务） | 消息历史 `items`、调用栈增长/崩溃、队列进出 | 用 **`append: {节点id: "[2] 新条目"}`**（默认蓝底高亮新增行！也可写 `{v: "...", tone: "del"}`）或 **`pop: [节点id]`** |

### 3. 文字与节奏铁律（防八股、防术语轰炸）

- **严格 5–7 帧**（蓝图 4–6 帧）。
- **每帧 `detail` 用大白话说人话（50–160 字）**：
  - 禁用咨询味黑话（不要写“判别联合、唯一线格式、南向适配层、横切契约、双视图对账、序列化兼容面”）。
  - **每帧最多 1 个真实代码标识符**，先用大白话+具体样例说清发生了什么，再括号附代码名。
  - **禁止重复车轱辘**：`index.html` 里不要把痛点/方案/代价反复写 3 遍！

---

## 二、高质量决策卡完整范例（照这个质感写！）

### `media/scenes/decision.yaml`

```yaml
layout: split

nodes:
  # 左列：朴素做法（嵌套调用，状态分裂）
  - id: naive_stk
    side: left
    kind: list
    text: "朴素做法：嵌套调用栈"
    sub: "A 直接 await B"
    tone: del
    items:
      - "栈1: 分诊.run(退订单#1024)"
  - id: naive_mem
    side: left
    kind: record
    text: "分裂的两份现场"
    tone: del
    rows:
      - "分诊历史: [退订单#1024]"
      - "退款历史: (空 / 重复传)"
      - "已用步数: 各算各的!"

  # 右列：本项目设计（单一状态 + 原地翻牌）
  - id: sdk_state
    side: right
    kind: record
    text: "Runner 唯一运行现场"
    sub: "全程 1 份"
    tone: accent
    rows:
      - "current_agent: 分诊 Agent"
      - "turns: 1 / 10"
      - "trace_id: tr_1024"
  - id: sdk_items
    side: right
    kind: list
    text: "共享事件清单 items"
    items:
      - "[0] 用户: 帮我退掉订单 #1024"

steps:
  - title: "1. 新需求：分诊要把订单 #1024 转给退款 Agent"
    detail: "上一站我们已经跑通了单 Agent 的 while 循环。现在用户发来“退订单 #1024”，分诊 Agent 识别出这是售后问题，需要把对话交给专门的退款 Agent 接手。"
    show: [sdk_state, sdk_items]
    focus: [sdk_items]

  - title: "2. 朴素写法撞墙：直接嵌套调用会撕裂现场"
    detail: "最直觉的写法是在分诊 Agent 里直接 await 退款 Agent 的 run。结果内存里叠出两层调用栈：两份对话历史归谁说不清、最大步数各算各的、中途要人工审批也没法整体存盘。"
    show: [naive_stk, naive_mem]
    focus: [naive_stk, naive_mem]
    append:
      naive_stk:
        - {v: "栈2: 退款.run() ← 新起一轮!", tone: del}
        - {v: "× 审批中断时外层栈帧无法存盘", tone: del}

  - title: "3. 本项目破局：把“转交”伪装成普通工具"
    detail: "设计者没有发明新语法，而是把目标 Agent 自动注册成一个普通工具 transfer_to_refund（封装在 Handoff 类里）。对大模型来说，转交和查天气一样，就是吐出一个工具调用。"
    focus: [sdk_items]
    append:
      sdk_items:
        - {v: "[1] 模型决定: 调 transfer_to_refund(#1024)", tone: accent}

  - title: "4. 关键动作：不压栈，只原地改 current_agent"
    detail: "外层循环看到这个特殊工具被选中后，根本不起新循环，而是把唯一状态卡里的 current_agent 原地从“分诊”改成“退款”，步数继续从 1 涨到 2，trace 还是同一条。"
    focus: [sdk_state]
    tone: {sdk_state: ok}
    patch:
      sdk_state:
        current_agent: {v: "退款 Agent (原地切换!)", tone: ok}
        turns: {v: "2 / 10 (同一预算)", tone: ok}

  - title: "5. 退款 Agent 接着同一张清单干活"
    detail: "下一轮循环自动拿着“退款 Agent 的指令 + 同一张事件清单”去问模型，所以退款 Agent 天然看得到用户刚才说的订单 #1024，不需要手工拼历史。"
    focus: [sdk_state, sdk_items]
    append:
      sdk_items:
        - {v: "[2] 退款 Agent: 准备调 refund_order(#1024)", tone: ok}

  - title: "6. 代价与扩展边界"
    detail: "这套设计的代价是：如果你想只把部分历史交给下一个 Agent，必须额外配过滤器裁剪清单；而且如果你真的需要“A 调 B 干完活再把结果还给 A”，就得用另一套“把 Agent 当普通工具”的机制，不能混用。"
    focus: [sdk_state, sdk_items]
```

### `card.yaml`

```yaml
kit: 1
id: dec-02-handoff
kind: decision
title: 撞墙 #1：多 Agent 怎么交接才不撕裂历史与预算？
questions:
  - 为什么不直接让 Agent A 调用 Agent B 的 run()？
  - Handoff 切换 Agent 时，历史消息和步数上限怎么保持统一？
summary: 用“退订单 #1024”对比嵌套调用栈与原地换指针：把转交包装成普通工具，在同一循环里切换 current_agent，守住唯一状态与预算。
anchors:
  - src/agents/handoffs/__init__.py#Handoff
  - src/agents/run_internal/run_steps.py#NextStepHandoff
tags: [evolution, handoff, state]
language: zh
context:
  role: 核心骨架 2/4 · 多 Agent 交接
  problem: 嵌套调用会把对话历史、步数预算和中断现场撕成两份
  tradeoff: 把转交做成工具并原地换 current_agent，代价是按需过滤历史要额外配 input_filter
```

### `index.html`（极简无废话：1 句故事承接 → 直接进舞台 → 底部给 Agent 下指令指南）

```html
<!doctype html>
<html lang="zh">
<head>
  <meta charset="utf-8">
  <title>撞墙 #1：多 Agent 怎么交接才不撕裂历史与预算？</title>
  <link rel="stylesheet" href="atlas-kit:1.css">
</head>
<body>
  <p class="ex-lead">承接上一站：单 Agent 的 while 循环已经跑通，现在“退订单 #1024”需要从分诊 Agent 转给退款 Agent 接手——看两种设计在内存里长什么样。</p>

  <ex-scene src="atlas-media:decision" source="illustrative"
            caption="左：嵌套调用导致调用栈与状态分裂；右：原地改写 current_agent，同一份状态与事件清单无缝接力。"></ex-scene>

  <ex-brief>
    <div><b>不能破的契约</b><span>一次运行全程只能有一份 <code>RunState</code> 与一个外层循环；交接只能切换当前 Agent 指针，绝不能在循环内部再嵌套调用 <code>Runner.run</code>。</span></div>
    <div><b>指挥 Agent 改这里</b><span>要改“转交时给下一个 Agent 看哪些历史”或加交接前钩子，直接让 Agent 改 <a href="atlas://src/agents/handoffs/__init__.py#Handoff">Handoff</a>；要改切换瞬间的循环调度，改 <a href="atlas://src/agents/run_internal/run_steps.py#NextStepHandoff">NextStepHandoff</a>。</span></div>
  </ex-brief>

  <script src="atlas-kit:1.js"></script>
</body>
</html>
```

---

## 三、蓝图卡（`repo-blueprint`）的写法要点

- 标题直白，例如 `100 行极简骨架：跟着“退订单 #1024”看懂全仓`。
- 场景用 `layout: layers`（4–6 帧），第 1 帧定下主角故事，第 2–4 帧用 `record` / `list` 演完 100 行最小骨架如何跑完一笔请求，第 5 帧清晰区分 **“外围扩展插件（挂在骨架接口上，先不细看）”** 和 **“工程杂活黑盒”**。
- 动画下方放：
  1. `<ex-plumbing label="可直接当黑盒交给 Agent 的工程杂活与外围扩展">`（清清楚楚列出哪些目录先不用管）；
  2. 2–3 个最硬核的 `<ex-qa>`（面试官必问的“如果让你从零重写，哪 3 块不能省？”、“我要加一个新能力先动哪儿？”）。

## 四、烘焙、校验与落库

```bash
codeatlas card bake <draft-dir>
codeatlas card validate <draft-dir> -r <repo>
codeatlas card apply <draft-dir> -r <repo>
```
