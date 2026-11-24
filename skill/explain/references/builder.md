# 制卡指南：声明式 `<ex-scene>` 蓝图卡与决策卡

> 核心原则：**模型只负责提炼设计思想、写 30–60 行声明式场景 YAML；排版、坐标、防重叠、暗色模式与全屏放映朗读全部交给引擎。**

## 一、每张卡的固定 5 幕结构（严格 5–8 帧）

### 类型 1：核心设计决策卡（`kind: decision`，5–8 帧）

| 幕 | 帧数 | 讲什么 |
|---|---|---|
| **1. 全局定位 + 痛点撞墙** | 1 帧 | 我们在整个系统的哪一块？如果用最朴素的直觉方案，会撞上什么墙（OOM / 耦合 / 延迟 / 不可扩展）？ |
| **2. 方案对比（Why B over A）** | 1 帧 | 朴素方案 A（红/警告色） vs 本项目设计 B（绿/强调色），一眼看出核心思路差异。 |
| **3. 核心机制演示（真实样例）** | 2–4 帧 | 用 **1 个具体、来自代码真实字段/结构的极简样例**，演示核心数据或状态如何一步步转换。**屏蔽边界 guard、异常处理和语言语法！** |
| **4. 代价、边界与扩展点** | 1 帧 | 这个设计接受了什么代价/前提假设？未来要优化或扩展时，瓶颈和抓手在哪里？ |

### 类型 2：系统设计蓝图卡（`kind: blueprint`，全仓 1 张，4–6 帧）

1. **一句话主创定位**（解决什么问题 + 3 个硬约束）
2. **顶层架构分块**（`layout: layers` 展示 3–5 个核心层次/区域如何分工，4–6 帧逐层点亮全貌与数据流向）
3. **显式黑盒区（`<ex-plumbing>`）**：列出 3–6 个“Agent 杂活区”，告诉读者不用深究实现
4. **面试官高频追问（3–5 个 `<ex-qa>`）**：每个问题 2–4 句给出主创级回答，并附上对应的 `atlas://` 节点链接

---

## 二、声明式 `<ex-scene>` YAML 写法（无需算像素坐标！）

在 `<card-dir>/media/scenes/<name>.yaml` 中写入场景，然后运行 `codeatlas card bake <card-dir>`。

### 支持的 4 种自动布局（`layout`）

1. **`layout: flow`**：从左到右流水线（每行最多 4 个节点，自动换行；可用 `row: 0|1` 手动分行）。适合数据变形、请求流转。
2. **`layout: compare`**：上下双泳道对比！节点加 `lane: naive`（上行）或 `lane: design`（下行）。适合讲“为什么选 B 不选 A”。
3. **`layout: layers`**：自上而下居中分层架构！节点加 `row: 0 | 1 | 2`。适合讲系统总架构、模块边界。
4. **`layout: grid`**：显式行列网格！节点加 `row: 0..N, col: 0..M`。适合讲矩阵/张量、状态表、多对多映射。

### 节点与移动语法（极简、零重叠）

- `kind`: `box`（主节点，默认）| `chip`（移动的数据/样本牌）| `bar`（进度/占比条，`value: 0..1`）| `label`（短标签）
- `tone`: `default` | `accent`（当前高亮）| `ok`（好的设计/通过）| `warn`（注意/代价）| `del`（朴素方案撞墙/淘汰）| `muted`（弱化/杂活）
- **符号化移动（无需写 `[x, y]`）**：在 step 的 `move` 里直接写 `"@节点id"`、`"@节点id:above"` 或 `"@节点id:below"`！
  - 例：`move: {req: "@router:above"}` 会自动把 `req` 移动到 `router` 正上方居中！
- **文字长度建议**：`text` ≤ 14 个汉字（或 22 英文字符），`sub` ≤ 18 个汉字，确保框内清爽可读；把完整解释放进每步的 `detail`（60–220 字，说人话，先讲为什么再讲机制，放映时会自动朗读）。

### 完整 YAML 样例（`media/scenes/decision.yaml`）

```yaml
layout: compare

nodes:
  # 上行：朴素方案（lane: naive）
  - {id: n_in,  lane: naive,  text: "全部历史消息", sub: "200 轮对话", tone: muted}
  - {id: n_llm, lane: naive,  text: "直接塞进 LLM", sub: "Token 爆炸 / 遗忘指令", tone: del}

  # 下行：本项目设计（lane: design）
  - {id: d_in,  lane: design, text: "原始事件流",   sub: "user + tool_result"}
  - {id: d_cut, lane: design, text: "窗口裁剪器",   sub: "保留系统契约 + 近 N 轮", tone: accent}
  - {id: d_out, lane: design, text: "紧凑上下文",   sub: "稳定 < 8k tokens", tone: ok}
  - {id: tok,   lane: design, kind: chip, text: "req #42", sub: "120k tok", tone: accent}

edges:
  - {from: n_in, to: n_llm, label: "O(N) 膨胀", dashed: true}
  - {from: d_in, to: d_cut}
  - {from: d_cut, to: d_out, label: "有界窗口"}

steps:
  - title: "1. 痛点：朴素直传为什么会撞墙？"
    detail: "多轮 Agent 任务会产生大量工具输出，如果每轮都把全量历史原样塞给模型，不仅上下文迅速超限，还会稀释最顶层的系统约束。"
    show: [n_in, n_llm]
    focus: [n_in, n_llm]
  - title: "2. 设计取舍：引入显式上下文裁剪层"
    detail: "本项目没有把历史管理交给调用方，而是在进入模型前插入独立的裁剪器：永远锚定系统指令与工具定义，只对中间轮次做预算裁剪。"
    show: [d_in, d_cut, d_out]
    focus: [d_cut]
  - title: "3. 真实样本进入：120k token 的长会话"
    detail: "假设一次调试会话已经累积到 120k token，原始事件流包含系统提示词、5 次工具调用结果和最新提问。"
    show: [tok]
    focus: [tok, d_in]
    move: {tok: "@d_in:above"}
  - title: "4. 裁剪器按优先级保头保尾"
    detail: "裁剪器先锁定 system prompt 与最近一轮工具契约，再把早期冗长的工具输出折叠为摘要，避免截断半截 JSON 导致接口报错。"
    focus: [tok, d_cut]
    move: {tok: "@d_cut:above"}
    sub: {tok: "压缩至 6.4k tok"}
  - title: "5. 交付有界上下文与已知代价"
    detail: "最终送给模型的上下文稳定在预算内，延迟和成本可控；代价是超早期的原始工具日志不可回溯，若需精查必须重新调用工具。"
    focus: [tok, d_out]
    move: {tok: "@d_out:above"}
    tone: {tok: ok}
```

---

## 三、`card.yaml` 与 `index.html` 规范

### `card.yaml`（必须包含 `kind` 和 `context` 全局 GPS）

```yaml
kit: 1
id: dec-context-trimming          # 蓝图卡固定用 repo-blueprint，决策卡用 dec-<slug>
kind: decision                    # blueprint | decision | drilldown
title: 为什么不直接全量传历史：显式上下文裁剪设计
questions:
  - 为什么不把全部对话历史直接传给模型？
  - 裁剪上下文时如何避免截断半截工具调用？
summary: 为解决多轮工具输出撑爆上下文的问题，在模型入口前插入按优先级保头保尾的裁剪层，用可预测成本换取丢弃早期原始日志的代价。
anchors:
  - src/runtime/context.py#ContextTrimmer
  - region:core-runtime
tags: [architecture, decision, context]
language: zh
context:
  role: 核心运行时 · 上下文管理
  problem: 多轮工具返回体积巨大，全量传历史会触发上下文溢出并稀释系统指令
  tradeoff: 用显式裁剪层换取成本与延迟可控，代价是超早期原始工具输出需重查
```

### `index.html`（简洁、结构化、无裸 SVG）

```html
<!doctype html>
<html lang="zh">
<head>
  <meta charset="utf-8">
  <title>为什么不直接全量传历史：显式上下文裁剪设计</title>
  <link rel="stylesheet" href="atlas-kit:1.css">
</head>
<body>
  <h1>为什么不直接全量传历史：显式上下文裁剪设计</h1>

  <ex-brief>
    <div><b>核心痛点</b><span>多轮工具返回体积巨大，全量传历史会触发上下文溢出并稀释系统指令。</span></div>
    <div><b>设计选择</b><span>在模型调用前引入独立的 <code>ContextTrimmer</code>，锁死系统契约并按预算折叠早期工具输出。</span></div>
    <div><b>代价边界</b><span>超早期原始日志不可直接回溯；适合长任务执行，不适合逐字审计历史。</span></div>
  </ex-brief>

  <ex-scene src="atlas-media:decision" source="illustrative"
            caption="朴素直传 vs 显式裁剪层：一笔 120k token 会话如何被安全压缩到有界窗口。"></ex-scene>

  <ex-tradeoff>
    <ex-alt label="朴素方案：全量拼接历史">实现最简单，但超过窗口直接报错，且早期噪音严重稀释核心指令。</ex-alt>
    <ex-pick label="本项目设计：保契约窗口裁剪">保证工具调用对（call + result）成对保留，永不破坏协议格式，成本可预测。</ex-pick>
  </ex-tradeoff>

  <ex-qa q="这套设计落在代码的哪里？">
    <p>核心裁剪策略集中在 <a href="atlas://src/runtime/context.py#ContextTrimmer">ContextTrimmer</a>，由
    <a href="atlas://src/runtime/loop.py#Runner.run">Runner.run</a> 在每轮模型调用前统一触发。</p>
  </ex-qa>

  <script src="atlas-kit:1.js"></script>
</body>
</html>
```

> **数据来源诚实规则**：`<ex-scene>` 和 `<ex-table>` 必须声明 `source="real"`（附 `origin="文件或命令"`）或 `source="illustrative"`。所有提到的类名、方法名、路径、数字常量必须从真实源码读取，严禁编造。

## 四、烘焙、校验与落库（三连命令）

```bash
codeatlas card bake <draft-dir>
codeatlas card validate <draft-dir> -r <repo>
codeatlas card apply <draft-dir> -r <repo>
```

三条全绿即可，无需再跑手写 SVG 的 `qa.mjs`。
