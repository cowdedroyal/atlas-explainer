# 制卡指南：资深导师白板风 + 声明式渲染引擎原子原语

> **语法示范声明**：下方 YAML 用中性的“定时发稿去重与重试”示范引擎原语与导师口吻。写目标仓库卡片时，**严禁借用本范例中的任何业务词汇**，必须完全使用目标仓库原生故事与真实代码锚点。

## 一、资深导师白板口吻（核心红线！）

把每一帧的 `detail` 当作**你在白板前给一位聪明同事讲课的口语稿**（同时也是放映模式的语音朗读稿）：

| ❌ 机器念源码（严禁！） | ✅ 资深导师白板聊天风（照这个写！） |
|---|---|
| `needs_backout() = not running or not _slot or bool(_slot.closing) or downloader.needs_backout()；0 < CONCURRENT_REQUESTS(16) <= len(self.active) 或超 RESPONSE_MAX_ACTIVE_SIZE=5_000_000 返回 True。` | `你想想，如果队列里一下子涌出 500 个请求，全放出去对方网站和自己内存都会崩。所以引擎装了个“刹车灯”——架构里叫背压（Backpressure）。只要两条红线踩中任意一条：正在下载的超过 16 个，或者内存里还没消化的响应超过 5 MB，刹车灯就亮，先暂停领新活，等手里这批消化完再放行。` |
| `ProcessedResponse.new_items 收进 ToolCallItem；functions 记下 ToolRunFunction，execute_tools_and_side_effects 调 on_invoke_tool。` | `大模型这回没直接回答，而是吐出一张“工具调用单”。引擎把它拆成标准条目记进清单，顺着这张单子去跑本地函数拿到真实结果，再把结果作为下一条回填进同一张清单。` |

**三条口吻铁律**：
1. **旁白不念代码表达式与下划线私有变量**：凡是 `foo_bar()`、`a.b.c`、`_private_slot`、`x == 0 and y` 一律踢出 `detail`！代码真名放在图里的 `sub`、底部专业对照表和 `atlas://` 锚点里。
2. **启发式设问 + 精准局部数字/规则**：保留真正有含金量的局部细节（如 `16 并发`、`5 MB 上限`、`4 个核心映射字段`、`跳过一次去重标记`），但用人话把“为什么设这个规则”讲顺。
3. **自然融入专业术语**：用“……——专业上叫 XX（英文）”的方式顺手点出术语，再在底部对照表做系统归纳。

---

## 二、渲染引擎原子原语速查（模型只管内容，引擎兜底零重叠）

| 原语 | 怎么写 | 引擎自动帮你做什么 |
|---|---|---|
| `layout` | `split` / `flow` / `layers` / `grid` | 自动算坐标与宽阔列间距，全仓至少混用 2–3 种 |
| `kind: record` | `text` + `sub` + `rows: ["k: v", ...]` | 标题/副标题自动上下分行；超长 `k+v` 自动堆叠折行并撑高卡片，**永不撞车** |
| `kind: list` | `text` + `sub` + `items: ["[0] ...", ...]` | 有序条目列表；超长行自动折行 |
| `patch` / `append` / `pop` | 在 step 里局部改某字段或追加行 | 被改字段自动绿高亮，新增行自动蓝高亮 |
| **`badge`**（动态印章） | `badge: {naive: "✗ 撞墙", gate: "✓ 放行"}` 或 `{gate: {text: "⏸ 暂停", tone: "warn"}}` | 在节点右上角弹出醒目状态印章，写 `""` 清除 |
| **`edges` + `active_edges`** | `edges: [{from: a, to: b, label: "先算指纹"}]`（**标签 ≤ 12 汉字！**）；step 可写 `active_edges: [[a, b]]` | 双向边自动分开弯成弧线，跨盒边自动绕行；**每帧只点亮活跃边并显示置顶胶囊标签，其余边自动淡化隐藏标签** |

---

## 三、8 帧深度 `flow` 范例（含 `badge` + `active_edges` + 导师口吻）

### `media/scenes/decision.yaml`

```yaml
layout: flow

nodes:
  - id: job
    row: 0
    kind: record
    text: "① 任务单（接力上一站）"
    sub: "JobPayload"
    tone: accent
    rows:
      - "job_id: post-42"
      - "version: v1"
      - "attempt: 1"

  - id: gate
    row: 0
    kind: record
    text: "② 指纹闸门"
    sub: "Deduper.fingerprint"
    tone: default
    rows:
      - "fingerprint: (未计算)"
      - "seen_set: {post-41}"
      - "decision: 等待判定"

  - id: store
    row: 0
    kind: list
    text: "③ 持久化队列"
    sub: "DiskQueue"
    tone: ok
    items:
      - "[0] post-41 (done)"

  - id: naive
    row: 1
    kind: list
    text: "朴素重投的后果"
    sub: "不做指纹去重"
    tone: del
    items:
      - "[×] 超时重投 post-42 → 线上发出两篇重复文章!"

edges:
  - {from: job, to: gate, label: "先算内容指纹"}
  - {from: gate, to: store, label: "放行才入队"}
  - {from: job, to: naive, label: "朴素直入队列", dashed: true}

steps:
  - title: "1. 承接上站：post-42 已就绪，但网络抖动会触发重投"
    detail: "上一站我们已经把单次发稿跑通了。可线上网络随时会抖动——你想想，如果调度器等了 5 秒没收到回执，把同一个任务 post-42 又发了一遍，怎么保证绝不发出两篇一模一样的文章？"
    show: [job, store]
    focus: [job]

  - title: "2. 朴素做法撞墙：直接排队就会重复执行"
    detail: "最直觉的写法是来一条就塞一条进队列。但超时不代表上次真的失败，很可能上一次已经在发了；直接重排，队列里就会躺着两条 post-42，副作用根本撤不回。"
    show: [naive]
    focus: [job, naive]
    active_edges: [[job, naive]]
    badge: {naive: "✗ 重复发稿"}
    append:
      naive:
        - {v: "[×] 两条 post-42 并发发出，无法撤销", tone: del}

  - title: "3. 破局第一步：按业务内容算指纹（幂等键）"
    detail: "所以设计者在队列门口装了一道闸门。关键细节在于：指纹绝不能用随机请求号来算，而是只拿“文章编号 + 内容版本号”拼起来算哈希——这在工程里叫幂等键（Idempotency Key）。"
    show: [gate]
    hide: [naive]
    focus: [job, gate]
    active_edges: [[job, gate]]
    patch:
      gate:
        fingerprint: {v: "hash(post-42, v1) = a91c", tone: accent}

  - title: "4. 首次抵达未见过：记下指纹并放行"
    detail: "闸门查了一遍已见集合，里面还没有 a91c，立刻把 a91c 写进去并亮起绿灯放行。任务 post-42 稳稳排进持久化队列第 1 号位，等着后台消费。"
    focus: [gate, store]
    active_edges: [[gate, store]]
    badge: {gate: "✓ 放行入队"}
    patch:
      gate:
        seen_set: {v: "{post-41, a91c}", tone: ok}
        decision: {v: "放行（首次出现）", tone: ok}
    append:
      store:
        - {v: "[1] post-42 fp=a91c (待发)", tone: ok}

  - title: "5. 5 秒后超时重投抵达：重试次数涨到 2"
    detail: "果不其然，5 秒后调度器以为丢包，把重试次数加到 2 又推了一次 post-42。注意看，虽然重试次数变了，但文章编号还是 post-42、内容版本也还是 v1。"
    focus: [job]
    badge: {gate: ""}
    patch:
      job:
        attempt: {v: "2（超时重投）", tone: warn}

  - title: "6. 命中相同指纹：在门口直接拦截（入口去重）"
    detail: "闸门照样只拿编号和版本算哈希，结果还是 a91c，一查集合已经在里面了，当场亮黄牌丢弃！右边持久化队列纹丝不动，下游执行器根本不需要操心自己会不会被重复调用。"
    focus: [job, gate]
    active_edges: [[job, gate]]
    badge: {gate: "⏸ 命中跳过"}
    patch:
      gate:
        decision: {v: "跳过（a91c 已存在）", tone: warn}

  - title: "7. 真改稿再发：版本号升级自然算出新指纹"
    detail: "那你可能会问：如果作者真的改了文章内容、想合法地再发一遍怎么办？因为版本号从 v1 升到了 v2，算出的新指纹 b30f 不在集合里，闸门自动放行，既防了重投又不误杀更新。"
    focus: [gate, store]
    active_edges: [[gate, store]]
    badge: {gate: "✓ 新版放行"}
    patch:
      gate:
        fingerprint: {v: "hash(post-42, v2) = b30f", tone: accent}
        decision: {v: "放行（新版内容）", tone: ok}
    append:
      store:
        - {v: "[2] post-42 fp=b30f (待发)", tone: accent}

  - title: "8. 代价边界与下一站预告"
    detail: "这套设计的代价是：指纹集合会越攒越大，长跑任务必须落盘或加过期窗口。去重这道坎过了，但下一站我们会撞上新墙：不同发布渠道接口格式各不相同，怎么换渠道不改主流程？"
    focus: [job, gate, store]
```

---

## 四、`index.html` 标准模板（本站坐标 `<ex-map>` → 活体动画 → 专业对照表 → 主创自检追问 → Agent 修改指南）

```html
<!doctype html>
<html lang="zh">
<head>
  <meta charset="utf-8">
  <title>撞墙 #1：网络重投怎么保证绝不重复执行？</title>
  <link rel="stylesheet" href="atlas-kit:1.css">
</head>
<body>
  <ex-map>
    <span>① 任务封装</span><i>→</i><span class="on">★ ② 指纹去重</span><i>→</i><span>③ 渠道适配</span><i>→</i><span>④ 异步调度</span>
  </ex-map>

  <p class="ex-lead">承接上一站：post-42 已能单次发布，现在遇到超时重投——看看入口闸门怎么靠内容指纹把重复挡在队列之外。</p>

  <ex-scene src="atlas-media:decision" source="illustrative"
            caption="任务先过指纹闸门再进持久化队列：同版本重投原地跳过，改稿升级自动放行。"></ex-scene>

  <h3>专业表达对照（怎么跟面试官讲清这套设计）</h3>
  <table>
    <thead>
      <tr><th>白板大白话</th><th>专业架构术语</th><th>面试怎么一句讲清</th></tr>
    </thead>
    <tbody>
      <tr>
        <td>拿业务编号和版本算稳定哈希，不掺随机号</td>
        <td>幂等键（Idempotency Key / Fingerprinting）</td>
        <td>“我们以业务实体的内容哈希而非请求 ID 做幂等键，既拦住网络重投，又不误杀合法更新。”</td>
      </tr>
      <tr>
        <td>在入队门口统一拦截，下游保持无状态</td>
        <td>入口去重过滤器（DupeFilter / Ingress Guard）</td>
        <td>“把去重收敛在调度入口，让下游执行器天然幂等，避免各模块重复写防重逻辑。”</td>
      </tr>
    </tbody>
  </table>

  <details class="ex-quiz">
    <summary>主创自检追问：如果明天要把去重从单机内存换成分布式 Redis，你会动哪块、防什么坑？</summary>
    <p>只换指纹存储后端（把集合读写换成 Redis SETNX + TTL），绝对不要改指纹算法和主循环。要防两个坑：一是 TTL 不能短于最长重试窗口，否则重试包会穿透；二是需要考虑 Redis 抖动时是“宁可放行”还是“暂停入队”的降级策略。</p>
  </details>

  <ex-brief>
    <div><b>不能破的契约</b><span>指纹计算只能依赖决定业务结果的稳定字段，绝不能混入时间戳或随机请求号，否则重投必然穿透去重。</span></div>
    <div><b>指挥 Agent 改这里</b><span>要调整指纹字段，改 <a href="atlas://src/dedup.py#Deduper.fingerprint">Deduper.fingerprint</a>；要换指纹存储后端，改 <a href="atlas://src/dedup.py#Deduper.seen">Deduper.seen</a>。</span></div>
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
