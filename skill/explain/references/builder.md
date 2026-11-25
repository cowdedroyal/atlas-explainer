# 阶段 2：制卡指南（导师白板风 + 引擎原语 + 前置追问）

> **示范声明**：下方 YAML 用中性的“定时发稿幂等与重试”示范原语与结构，**严禁把本范例里的业务词带进目标仓库**。

## 一、讲解口吻：两拍教学法（先生活大白话例子 → 再专业术语逐点串联）

遇到核心机制、设计取舍或隐蔽死锁帧，按**两拍节奏**来写 `detail`（同张卡里的关联帧尽量沿用**同一个生活场景**，不要每帧硬换新比喻；简单承接/收口帧直说即可）：

1. **第一拍（纯生活大白话例子）**：先抛开代码，用 2–3 句日常场景（餐馆后厨、银行窗口、快递分拣等）让读者 10 秒建好画面，不硬塞术语。
2. **第二拍（专业术语讲实际操作，并逐点对应回刚才的例子）**：切回准确的专业工程表述，每说一个系统动作就顺手点出“（对应刚才例子里的 XX）”，让读者把专业概念直接挂钩到已听懂的画面上。

| ❌ AI 压缩包 / 念代码（禁写） | ✅ 两拍法示范（照这个节奏写） |
|---|---|
| `needs_backout() = not running or not _slot or downloader.needs_backout(); 超 16 并发或 5 MB 返回 True，删 5 秒心跳会永久卡死。` | **第 1 帧（背压）**：`想象一家小餐馆，后厨最多同时炒 16 道菜，出菜台只能摆 5 盘菜。前厅一口气塞 500 张单子，厨师和台面都会塌，所以满 16 锅或摆满 5 盘就先暂停接单。\n对应到实际操作，这就是背压机制（Backpressure）：引擎每次拉新请求前先查两条红线——在途并发是否到 16（对应 16 口锅）、未消化响应是否到 5 MB（对应摆满出菜台），踩中任意一条就暂停调度。`<br>**第 2 帧（心跳，沿用同一餐馆）**：`接着看这家餐馆：平时靠厨师炒完一道菜喊一声“有空锅了”来恢复接单。可万一锅全空了、只是台面摆满才停单，等服务员把菜端空时锅里没人炒菜，也就没人喊那一声，两边就会干瞪眼；墙上挂个每 5 秒响一次的闹钟就能救场。\n对应到事件循环，这就是周期心跳（Heartbeat）：平时靠完成回调唤醒调度（对应厨师喊一声）；触发内存背压且在途归零后，内存回收时没有任何回调唤醒，系统会永久卡死，因此每 5 秒跑一次定时心跳（对应墙上闹钟）主动重检。` |
| `备选方案 A 原地 sleep 重试会占死并发槽位；方案 B 回流队列代价是加跳过一次去重逃生阀。` | `想象银行有 16 个窗口。3 号窗口办到一半要等两分钟，或客户其实该去隔壁外汇柜台，原地堵着既占死窗口又走错流程；不如给客户重发张号回大厅重排，立刻腾出 3 号窗口，同时在号上盖个“仅限本次免检”的章防止取号机拦人。\n对应到实际操作，这就是异步回流重新调度（Re-enqueue）：重试/重定向中间件不原地等待，而是返回新请求回流调度器（对应重领号），既释放当前并发槽位（对应腾窗口），又让跨域跳转走新域名的限速和中间件（对应去外汇柜台）；代价是回流会再撞去重器（对应取号机），必须附带一次性跳过标记（对应免检章）。` |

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
