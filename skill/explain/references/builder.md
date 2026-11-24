# 制卡指南：8–10 帧深度活体动画 + 专业术语双轨对照

> **语法示范声明**：下方 YAML 仅用中性的“定时发稿任务去重与重试”演示语法与节奏。写目标仓库卡片时，**严禁借用本范例中的任何业务词汇**，必须完全使用目标仓库原生挖掘的主角故事与真实代码符号。

## 一、每张 `dec-*` 决策卡的 8–10 帧深度节奏

| 阶段 | 帧数 | 必须演清楚什么 |
|---|---|---|
| **起：接力 + 撞墙** | **第 1–2 帧** | 第 1 帧原样承接上一站结束时的真实状态/条目编号 + 抛出新需求；第 2 帧快演朴素改法在真实数据上怎么当场出事故（不拖沓！） |
| **承转：深演核心机制（正片！）** | **第 3–8 帧（5–6 帧）** | **把内部机制拆细演活**：具体新增/改写了哪个字段？数据怎么沿着 `edges` 箭头从模块 A 流进模块 B？转换前和转换后的真实字段长什么样？边界/恢复/防重跑具体靠哪个标志位拦住？ |
| **合：代价 + 预告下一站** | **第 9–10 帧（1–2 帧）** | 这个设计接受了什么代价/限制？最后一句自然引出“下一站主角任务又会撞上哪一堵墙” |

## 二、版式与活体组件规范

1. **按机制选布局（全仓至少用 2–3 种，禁止清一色 `split`）**：
   - `layout: split`：左右分栏（左 `side: left` 朴素崩溃 vs 右 `side: right` 本项目机制），适合演结构对比。
   - `layout: flow`：从左到右 2–3 列流水线（配 `row: 0|1` 和 `edges`），**特别适合演“输入对象 → 核心转换器/中间层 → 目标输出”**（如协议翻译、中间件洋葱模型、编译/解析管线）！
   - `layout: layers`：自上而下分层，适合蓝图或上下游契约边界。
   - `layout: grid`：行列网格（`row` + `col`），适合状态机/路由表/矩阵映射。
2. **必用活体组件 + 流向箭头**：
   - `kind: record`：带标题栏的键值卡片；用 `patch: {id: {字段: "新值"}}`（自动绿底高亮）或 `{v: "新值", tone: "warn"|"del"}` 演字段实时变化。
   - `kind: list`：带标题栏的有序列表/栈/队列；用 `append`（自动蓝底高亮）和 `pop` 演条目增删。
   - **`edges` 必填**：每张图用 `edges: [{from: a, to: b, label: "干什么"}]` 连接有因果/数据流向的节点，拒绝孤立摆放！
3. **语言双轨规则**：
   - 动画 `detail`（60–180 字/帧）：说人话、讲真实数据，每帧最多引入 **1 个真实代码名**；
   - 关键帧 `title` 可括号附 1 个标准架构术语（如 `5. 生成请求指纹去重（幂等键 / Idempotency Key）`）；
   - 完整术语对照放进动画下方的 **「专业表达对照表」**。

---

## 三、深度 8 帧 `flow` 范例（中性示范：演清内部流转与字段对照）

### `media/scenes/decision.yaml`

```yaml
layout: flow

nodes:
  - id: job
    row: 0
    kind: record
    text: "① 上站留下的任务单"
    sub: "来自 dec-01"
    tone: accent
    rows:
      - "job_id: post-42"
      - "attempt: 1"
      - "status: queued"

  - id: gate
    row: 0
    kind: record
    text: "② 幂等闸门 Deduper"
    sub: "指纹表"
    tone: default
    rows:
      - "fp_key: (未计算)"
      - "seen_set: {post-41}"
      - "decision: 等待判定"

  - id: store
    row: 0
    kind: list
    text: "③ 持久化队列 Queue"
    sub: "防崩溃丢失"
    tone: ok
    items:
      - "[0] post-41 (done)"

  - id: naive
    row: 1
    kind: list
    text: "对比：朴素重投的后果"
    sub: "无指纹校验"
    tone: del
    items:
      - "[×] 超时重投 post-42 → 发出两篇重复文章!"

edges:
  - {from: job, to: gate, label: "先算指纹"}
  - {from: gate, to: store, label: "放行才入队"}

steps:
  - title: "1. 承接上站：post-42 已入队，但网络抖动触发重投"
    detail: "上一站我们跑通了单次发布。现在调度器 5 秒没收到回执，把同一个任务 post-42 重投了一遍——怎么保证绝不发出两篇重复文章？"
    show: [job, store]
    focus: [job]

  - title: "2. 朴素改法撞墙：直接追加进队列会重复执行"
    detail: "最直觉的做法是收到任务直接追加到队列末尾。但网络超时不等于上次失败，结果队列里出现两条 post-42，线上发出两篇一模一样的文章。"
    show: [naive]
    focus: [naive]
    append:
      naive:
        - {v: "[×] 同任务跑两次，副作用无法撤销", tone: del}

  - title: "3. 破局第一步：先算稳定指纹（幂等键）"
    detail: "设计者在入队前加了一道闸门（Deduper），不看随机请求号，而是把文章编号和目标版本拼起来算哈希，得到稳定指纹 fp=a91c。"
    show: [gate]
    hide: [naive]
    focus: [gate]
    patch:
      gate:
        fp_key: {v: "hash(post-42, v1) = a91c", tone: accent}

  - title: "4. 首次命中未见过：写指纹并放行入队"
    detail: "闸门查已见集合里没有 a91c，立刻把 a91c 写进集合并判为放行；任务 post-42 带着指纹进入持久化队列第 1 号位。"
    focus: [gate, store]
    patch:
      gate:
        seen_set: {v: "{post-41, a91c}", tone: ok}
        decision: {v: "ALLOW（放行入队）", tone: ok}
    append:
      store:
        - {v: "[1] post-42 fp=a91c (pending)", tone: ok}

  - title: "5. 5 秒后重投抵达：attempt 涨到 2"
    detail: "此时网络超时触发的重试包抵达：任务编号仍是 post-42，只是重试次数变成 2，内容版本仍是 v1。"
    focus: [job]
    patch:
      job:
        attempt: {v: "2（超时重投）", tone: warn}
        status: {v: "retrying", tone: warn}

  - title: "6. 闸门算出相同指纹：原地拦截不入队（幂等性）"
    detail: "闸门用同样规则算出指纹仍是 a91c，一查集合已经存在，直接返回跳过；持久化队列纹丝不动，从根源消灭重复发布。"
    focus: [gate, store]
    patch:
      gate:
        decision: {v: "DROP（命中 a91c，跳过!）", tone: warn}

  - title: "7. 真改稿再发：版本号变 v2 算出新指纹"
    detail: "那如果作者真的修改了文章内容要重新发布呢？因为内容版本从 v1 变成 v2，算出的新指纹 b30f 不在集合里，闸门会正常放行，不会误杀合法更新。"
    focus: [gate, store]
    patch:
      gate:
        fp_key: {v: "hash(post-42, v2) = b30f", tone: accent}
        decision: {v: "ALLOW（新版本放行）", tone: ok}
    append:
      store:
        - {v: "[2] post-42 fp=b30f (pending)", tone: accent}

  - title: "8. 代价边界与下一站预告"
    detail: "代价是指纹集合会随历史增长，必须配过期窗口或落盘索引。现在去重稳了，但下一站我们会撞上新墙：多个发布渠道格式各不相同，怎么换渠道不改主流程？"
    focus: [job, gate, store]
```

---

## 四、`index.html` 标准模板（开屏直奔动画 + 专业表达对照表 + Agent 修改指南）

```html
<!doctype html>
<html lang="zh">
<head>
  <meta charset="utf-8">
  <title>撞墙 #1：网络重投怎么保证不发重？</title>
  <link rel="stylesheet" href="atlas-kit:1.css">
</head>
<body>
  <p class="ex-lead">承接上一站：post-42 已能单次发布，现在遇到超时重投——看指纹闸门如何在不改主循环的情况下挡住重复执行。</p>

  <ex-scene src="atlas-media:decision" source="illustrative"
            caption="任务单经指纹闸门判定后再进入持久化队列：相同内容重投原地丢弃，版本更新自动放行。"></ex-scene>

  <h3>专业表达对照（怎么跟面试官讲清这套设计）</h3>
  <table>
    <thead>
      <tr><th>动画里的大白话</th><th>专业架构术语</th><th>面试怎么一句讲清</th></tr>
    </thead>
    <tbody>
      <tr>
        <td>用文章 ID + 版本号算出的稳定指纹</td>
        <td>幂等键（Idempotency Key / Request Fingerprinting）</td>
        <td>“我们以业务实体的内容哈希而非请求 ID 做幂等键，既能拦截网络重投，又不会误杀真实更新。”</td>
      </tr>
      <tr>
        <td>入队前先查指纹表再放行</td>
        <td>入口拦截 / 去重过滤器（DupeFilter）</td>
        <td>“把去重收口在入队边界，让下游执行器保持无状态，避免在各处散落重复检查。”</td>
      </tr>
    </tbody>
  </table>

  <ex-brief>
    <div><b>不能破的契约</b><span>指纹计算只能依赖决定业务结果的稳定字段，绝不能混入时间戳或随机请求号，否则重投必然穿透去重。</span></div>
    <div><b>指挥 Agent 改这里</b><span>要调整参与指纹计算的字段，改 <a href="atlas://src/dedup.py#Deduper.fingerprint">Deduper.fingerprint</a>；要换指纹存储后端（如从内存换 Redis），改 <a href="atlas://src/dedup.py#Deduper.seen">Deduper.seen</a>。</span></div>
  </ex-brief>

  <script src="atlas-kit:1.js"></script>
</body>
</html>
```

## 五、烘焙、校验与落库

```bash
codeatlas card bake <draft-dir>
codeatlas card validate <draft-dir> -r <repo>
codeatlas card apply <draft-dir> -r <repo>
```
