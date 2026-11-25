# 阶段 2：制卡指南（导师白板风 + 引擎原语 + 前置追问）

> **示范声明**：下方 YAML 用中性的“定时发稿幂等与重试”示范原语与结构，**严禁把本范例里的业务词带进目标仓库**。

## 一、导师白板口吻（讲清「为什么」和「删掉会怎么死」）

| ❌ 机器念代码 / 稻草人（禁写） | ✅ 资深导师白板聊天风（照这个写） |
|---|---|
| `needs_backout() = not running or not _slot or downloader.needs_backout()` | `你想想，如果同时放出去 500 个请求，内存和目标站都会爆。引擎在门口装了“刹车灯”（背压 Backpressure）：在途超过 16 个或未消化响应超过 5 MB 就暂停领新活。如果删掉 5 秒心跳兜底，内存释放后没人再敲门，整条流水线就会永久卡死。` |
| `朴素做法只有字符串所以撞墙。` | `备选方案 A 是在中间件里直接原地 sleep 等重试，代码最直觉；但那样会把当前并发槽位占死，跨域跳转还会借错域名限速槽。所以架构选了方案 B：返回新请求回流调度器重新排队——代价是必须引入“跳过一次去重”逃生阀，否则会被去重器拦死。` |

**记住**：口播 `detail` 严禁出现 `_private` 下划线私有名与 `fn(a=b)` 代码调用（`validate` 会直接报错拦截）；代码符号安静留在节点 `sub`、对照表和 `atlas://` 锚点里。

## 二、渲染引擎原子原语速查（全仓混用 ≥2 种布局）

- `layout`: `split` / `flow` / `layers` / `grid`（自动算坐标与宽间距，3–5 张卡不要全用同一种）
- `kind: record` / `list`: `text` + `sub` + `rows` / `items`；step 用 `patch` / `append` / `pop` 演活真实字段变化
- `badge`: 关键帧右上角状态印章（如 `badge: {gate: "✗ 撞墙"}`、`{gate: "✓ 放行"}`、`{gate: {text: "⏸ 暂停", tone: "warn"}}`，`""` 清除）
- `edges` + `active_edges`: 边标签短而准（≤ 12 汉字），多边场景用 `active_edges: [[a, b]]` 只点亮当前动作的 1–2 条边；引擎自动弯折避让并淡化无关连线。

## 三、场景 YAML 节奏建议（`dec-*` 卡 8–10 帧）

1. **第 1–2 帧**：原样承接上站状态（不重置从 `[0]` 重来）+ 抛出真实矛盾与**备选方案 A** 的具体失效/瓶颈（贴 `badge: "✗ ..."`）；
2. **第 3–5 帧**：演透**实际方案 B** 的核心数据结构变化与关键阈值/规则；
3. **第 6–7 帧**：演透**非顺风分支**（短路折返 / 异常恢复 / 中断续跑 / 删掉某保护件引发的死锁或死循环）；
4. **第 8 帧**：收口方案 B 的**真实代价/不兼容边界**，交出状态棒并预告下一站。

```yaml
layout: flow
nodes:
  - {id: job, row: 0, kind: record, text: "① 任务单（承接上站）", sub: "JobPayload", tone: accent,
     rows: ["job_id: post-42", "version: v1", "attempt: 1"]}
  - {id: gate, row: 0, kind: record, text: "② 指纹闸门", sub: "Deduper", tone: default,
     rows: ["fingerprint: (待算)", "decision: 等待判定"]}
  - {id: store, row: 0, kind: list, text: "③ 持久化队列", sub: "DiskQueue", tone: ok,
     items: ["[0] post-41 (done)"]}
edges:
  - {from: job, to: gate, label: "先算内容指纹"}
  - {from: gate, to: store, label: "放行才入队"}
steps:
  - title: "1. 承接上站：post-42 遇超时重投"
    detail: "上一站单次发稿已跑通。如果 5 秒没收到回执触发重投，怎么避免发出两篇重复文章？"
    show: [job, store]
    focus: [job]
  # ……中间 5–6 帧依次演：备选方案 A 失效 → 方案 B 演进 → 异常/重试/版本号升级分支……
  - title: "8. 代价边界与下站预告"
    detail: "代价是已见集合会持续膨胀，长跑必须换持久化存储并控制过期窗口。下一站看多渠道适配。"
    focus: [job, gate, store]
```

## 四、`index.html` 标准结构（坐标 → **前置自检追问** → 动画 → 真实取舍 → 术语表 → Agent 红线）

```html
<!doctype html>
<html lang="zh">
<head>
  <meta charset="utf-8">
  <title>决策 #1：入口指纹去重 vs 执行器防重</title>
  <link rel="stylesheet" href="atlas-kit:1.css">
</head>
<body>
  <ex-map>
    <span>① 任务封装</span><i>→</i><span class="on">★ ② 指纹去重</span><i>→</i><span>③ 渠道适配</span><i>→</i><span>④ 异步调度</span>
  </ex-map>

  <p class="ex-lead">承接上站状态：post-42 已就绪，现在面对超时重投——为什么要在调度入口按内容算指纹，而不是让每个下游执行器自己防重？</p>

  <details class="ex-quiz">
    <summary>先想 10 秒再看动画：如果让你把“按租户头去重”加进系统，该在哪一层写入该请求头？如果加晚了会发生什么？</summary>
    <p>必须在进入调度入口之前就写入（例如生产端或上游拦截层），绝不能等到出队后的发送中间件才补头——因为指纹在入队瞬间就算完了，补晚了会导致去重彻底失效。</p>
  </details>

  <ex-scene src="atlas-media:decision" source="illustrative"
            caption="任务先过指纹闸门再进队列：同版本重投跳过，升级版本放行，强制重试走一次性逃生阀。"></ex-scene>

  <ex-tradeoff>
    <ex-alt label="备选方案 A：在下游执行器各自查库防重">
      每个下游渠道各自查历史表，看起来不改动调度队列；但重复任务已经占用了队列内存与磁盘持久化空间，且每次新增渠道都要重抄防重逻辑，极易漏写。
    </ex-alt>
    <ex-pick label="实际方案 B：调度入口统一算内容指纹 [有据：docs/dedup.md]">
      入队前统一算内容哈希拦截，下游天然保持无状态。<b>真实代价</b>：① 强制重试必须带一次性跳过标记，否则会被门口误杀；② 指纹集合只增不减，百万级任务必须换磁盘/SQLite 后端，且与基于内存对象引用的闭包回调不兼容。
    </ex-pick>
  </ex-tradeoff>

  <h3>专业表达对照</h3>
  <table>
    <thead>
      <tr><th>白板大白话</th><th>专业架构术语</th><th>面试怎么一句讲清</th></tr>
    </thead>
    <tbody>
      <tr>
        <td>拿业务编号和版本算稳定哈希，不掺随机号</td>
        <td>幂等键（Idempotency Key / Fingerprinting）</td>
        <td>“用稳定内容哈希而非随机请求 ID 做幂等键，既拦重投又不误杀合法更新。”</td>
      </tr>
    </tbody>
  </table>

  <ex-brief>
    <div><b>公开扩展口</b><span>调整指纹字段配 <code>FINGERPRINTER_CLASS</code>（对应 <a href="atlas://src/dedup.py#Fingerprinter">Fingerprinter</a>）；换存储后端配 <code>DUPEFILTER_CLASS</code>，不要直接改调度器主循环。</span></div>
    <div><b>Agent 致命红线</b><span>① 参与指纹的字段必须在入队前就写入，绝不能在发送中间件才补；② 指纹必须跨进程稳定（严禁使用进程随机哈希）；③ 强制重试只能用一次性跳过标记，严禁全局关闭去重污染派生任务。</span></div>
  </ex-brief>

  <script src="atlas-kit:1.js"></script>
</body>
</html>
```

## 五、烘焙、机检闭环与落库（必跑！）

```bash
codeatlas card bake <draft-dir>
codeatlas card validate <draft-dir> -r <repo>   # 自动跑静态纯净度 + 数字阈值 + Chrome 几何审计
# 若返回 ok: false，逐条修掉 errors（缩边标签、清私有名/代码调用、避碰撞）再重新 bake → validate
codeatlas card apply <draft-dir> -r <repo>
```
