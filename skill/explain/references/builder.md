# 全仓生词本 `glossary.yaml` + 活体动画 + 最小单位 IO 卡稿指南

> **防抄袭铁律**：下方缓存合并 `Singleflight` 等示例仅示范**松弛聊天语气、动态框图手法与具体 IO 粒度**，**严禁把示范里的业务词搬进目标仓库**！

---

## 一、全仓共享「去黑话生词本」（`glossary.yaml`，主代理只写 1 次！）

新手看不懂真源码，90% 卡在不认识仓库自造的字段、类名和参数。**严禁字面翻译糊弄**（❌ 错误：`input_guardrails: 输入护栏列表`）。每个词必须捅破 **内存真身（`shape`）+ 大白话实质（`what`）+ 仓库真实例子（`example`）**：

```yaml
terms:
  inflight_calls:
    shape: "dict[str, _Call]（正在查库的同键请求登记表）"
    what: "按缓存 key 记下此刻正在查数据库的领头请求对象；后面同 key 请求发现表里有人在查，直接挂上去等同一个结果。"
    example: "商品 key='sku:42' 过期瞬间，第 1 个请求塞入 _Call()，后面 499 个请求看到 key 已在表里就不再查库。"
```

落库命令：`codeatlas glossary apply -f <tmp>/glossary.yaml -r <repo>`（右栏 IO 框里的字段名命中生词时，读者点一下就能看到 `what` 和 `example`）。

---

## 二、左栏「活体动画 + 真人松弛口播」标尺（拒绝静态聚光灯与模板腔！）

### 1. 动画必须像调试器一样“活”起来（编译器强制校验！）
- **区分轻重形态**：核心状态表用 `record`（键值行），队列/清单用 `list`，动作节点用 `box`，分支出口/小标签用 `chip`——**别把每张图都画成呆板的 6 个同款方块！**
- **每张卡至少 2–4 帧必须有状态跳变**：
  - `patch: { gate: { inflight: "sku:42 (等待:499)", db_hits: "1" } }` —— 让框里的计数、当前阶段、指针随步骤真变！
  - `append: { log_list: "广播结果并删 key" }` / `pop: [log_list]` —— 让列表真长出来！
  - `badge: { gate: "↻ 合并等待中" }` —— 在框右上角打上醒目的当前状态胶囊！

### 2. 口播（`detail`，110–210 字，每卡 5–9 帧按内容呼吸）怎么写出真人松弛感？
对比下面两段——**我们要的是 ✅ 标尺这种短句有呼吸、敢打具象比方、干脆点出关键函数名的聊天感**：

- ✅ **正面标尺（自然、具象、直点函数名，零模板套话）**：
  > *“想下次接着跑，得先把现场冻住。`to_state()` 把当前值班的对象、已经攒下的记录、跑到第几轮全装进状态快照里。你可以把它想成游戏存档：不是只存一句「停了」，而是把走到哪一格、手里攥着什么全记下来，否则恢复时根本不知道从哪接。”*
  > *“最常走的是查完工具再转一圈。模型第一次被问时其实没法直接回答，只说「帮我查下 42 号库存」，循环就真去跑查询函数，拿到库存数绕回顶部问模型第二次——第二次模型才拿着真数字说出最终答复。”*

- ❌ **反面教材（严禁出现！）**：
  1. **机械起手式复读**：严禁第 1 帧“你看左上角…”、第 2 帧“接着看右边…”、第 3 帧“注意看右下…”、第 4 帧“这里你可能会问…”套公式循环！也**严禁在左栏口播里硬扯“你看右边那三行代码”**——左栏只管把故事和图讲顺！
  2. **绕弯子说暗语**：明明代码里叫 `to_input_items()`，别扭捏绕成“仓库专门留了一个转换入口”；直接说出那 1 个核心函数/字段名比说暗语清楚十倍！
  3. **摘要压缩腔与分号排比**：禁止把三四件事挤成紧绷的书面长句或连用 `；` 排比。

---

## 三、右栏「B = f(A)」单文件卡稿规范

右栏把每个最小符号单位画成一张自上而下的流向图：**输入框 → 调用式 + 一句话 + 2–3 个步骤 → 输出框**，源码默认收起在最下面，读者点某个步骤才展开并跳到那几行。所以 `units` 里**不写句子，写结构**：

| 字段 | 写什么 | 铁律 |
|---|---|---|
| `symbol` | `path#Symbol`，必须是 code-atlas 最小单位 | 不许是整个大文件 |
| `call` | 用贯穿例子里的真实变量名写出完整调用式，如 `state = result.to_state()` | 纯代码、≤180 字；function/method 必填；**严禁写 `(...)` 省略参数** |
| `gist` | 一句中文：它把输入变成了什么 | ≤60 字，不写代码细节 |
| `in` / `out` | 1–3 个对象框 `{var, type, fields, more?}`；`fields` 只列**这个函数真正读到/写出**的 2–6 个字段；`more` 可选填该对象其他上下文具体字段（前端自动收进「完整字段」按钮，并会自动补齐类定义里的其余字段） | 字段名和值**只能是代码或字面量，不许夹中文**（字符串字面量里的中文除外）；**严禁出现 `...` / `…` 省略号**（如 `ModelResponse(...)` 会被编译器直接打回！）；单值 ≤180 字 |
| `steps` | 2–3 步，每步 `{text, match, reads, writes}`：`text` 一句中文（≤40 字），`match` 抄一段该步源码原文由编译器定位行号，`reads`/`writes` 写本步读了哪些 `in` 字段、写了哪些 `out` 字段 | 真正干活的代码在被调函数里时，加 `at: path#Helper` 让 `match` 去那里找 |
| `mark` | `out` 里最值得看的 1 个字段名 | 只标 1 个 |

**值怎么写（严禁 `...` / `…` 占位！）**：标量直接写（`10`、`None`、`'"Oakland"'` 注意 YAML 里字符串要带引号显示成代码字面量）；列表写成 YAML 列表，前端会显示摘要并带可点击展开按钮；**遇到嵌套对象或复合对象（如 `ModelResponse`、`SingleStepResult`、`Usage`）严禁写 `ModelResponse(...)` 偷懒**，必须写成 `{v: "简明具体摘要", sub: {字段: 具体值}}`——例如 `{v: "ModelResponse(output=[1 msg], usage=70tok)", sub: {output: "[ResponseOutputMessage(role='assistant', text='Sunny, 22C')]", usage: "Usage(requests=1, input_tokens=42, output_tokens=28)", response_id: "'resp_01'"}}`，让读者点一下就能逐层看清真值！**中文解释一律放进 `gist` 或 `steps[].text`，别塞进值里。**

**YAML 引号**：值里带 `[ ] { } , : #` 或以引号开头时，整体再用一层引号包起来，例如 `_current_step: 'NextStepInterruption([call_temp])'`、`input: '"What is the weather?"'`；写完先跑一次 `card compile`，YAML 解析错误会直接报行号。

**串联**：同一帧里如果第 2 个单位的输入就是第 1 个单位的输出（`in` 只有 1 个框且 `var` 同名），前端会直接从上一个输出框往下接箭头，不再重复画——所以相邻单位请沿用同一个变量名。

**非函数单位**（`class` / `field` / `constant` / 文档 `section`）：只写 `gist`，`in`/`out` 可省；常量、字段别硬凑输入输出。

```yaml
id: dec-01-singleflight
kind: decision              # 全景主骨架填 blueprint，核心亮点填 decision
order: 1                    # 主骨架填 0，亮点依次填 1, 2, 3...
nav_label: "防击穿合并"      # 顶部 <ex-map> 短标签（≤6字）
title: "★ 1. 并发防击穿：为什么在入口合并同键请求"
lead: "热点商品缓存过期的那一瞬间，500 个请求同时杀过来——按直觉各自查库当场打挂数据库，怎么让库只挨一次查？"
summary: "领头请求占坑回源，后续同键请求挂在同一张内存等待单上共享结果。"
tour_at: "src/cache/group.py#Group.do"

# 主骨架卡推荐配 1 道 10 秒破冰小问（显示在动画上方）
opening_quiz:
  q: "先想 10 秒再看动画：第 2 个同 key 请求进来时，靠什么知道已经有人去查数据库了？"
  a: "靠进程内的 `inflight_calls` 字典——只要 `'sku:42'` 还在字典里，后来者直接挂在同一个 `_Call` 事件上等结果。"

scene:
  caption: "领头请求查库，同键并发请求挂入内存等待单共享结果。"
  layout: layers            # flow | split | layers | grid（全仓混用 ≥2 种）
  nodes:
    - { id: reqs, row: 0, kind: box, text: "500 并发请求", sub: "同查 sku:42" }
    - { id: gate, row: 0, kind: record, text: "Group.do 闸门", rows: ["inflight: 空", "db_queries: 0"] }
    - { id: wait, row: 1, kind: chip, text: "搭便车等事件", sub: "499 个后来者" }
    - { id: fetch, row: 1, kind: chip, text: "真查数据库", sub: "仅 1 个领头羊" }
  edges:
    - { from: reqs, to: gate, label: "同键涌入" }
    - { from: gate, to: fetch, label: "首请求占坑" }
    - { from: gate, to: wait, label: "命中登记表" }
  steps:
    - title: "第 1 个请求进来：表里没人，自己占坑去查库"
      detail: "热点刚过期的第 1 毫秒，1 号请求先撞进 `Group.do`。它翻开 `inflight_calls` 一看还是空的，就立刻新建一张带事件锁的 `_Call` 等待单塞进表里，相当于在门口挂出「这件商品我正在查」的牌子，然后自己去跑真正的查库函数。"
      focus: [reqs, gate, fetch]
      active_edges: [[reqs, gate], [gate, fetch]]
      patch:
        gate: { inflight: "sku:42 → _Call(1人)", db_queries: "1" }
      badge:
        fetch: "⚡ 领头查库"
      units:
        - symbol: "src/cache/group.py#Group.do"
          call: "product = await group.do('sku:42', load_product_from_db)"
          gist: "同键只放一个请求去查库，其余的等它的结果"
          in:
            - var: self
              type: Group
              fields: { inflight_calls: "{}" }
            - var: args
              fields: { key: "'sku:42'", fn: load_product_from_db }
          steps:
            - { text: "表里没人，自己登记成领头", match: "call = _Call()", reads: [inflight_calls, key], writes: [inflight_calls] }
            - { text: "真正查一次数据库", match: "call.val = await fn()", reads: [fn], writes: [db_queries] }
          out:
            - var: self
              type: Group
              fields:
                inflight_calls: { v: "{'sku:42': _Call()}", sub: { "'sku:42'": "_Call(done=False)" } }
                db_queries: 1
          mark: [db_queries]

    - title: "后 499 个请求紧跟进来：不碰数据库，原地搭便车"
      detail: "紧接着同一毫秒里后 499 个请求也到了。它们进 `Group.do` 一查字典，发现 `'sku:42'` 已经挂着单子了，于是谁都不再去烦数据库，全都 `await` 在同一张 `_Call` 单子的完成事件上等现成答案。等 1 号请求把商品数据拿回来填进 `call.val`、并在 `finally` 里把键删掉，500 个人同时拿到同一份结果收工。"
      focus: [gate, wait]
      active_edges: [[gate, wait]]
      patch:
        gate: { inflight: "广播唤醒 → 清空", db_queries: "仍为 1" }
      badge:
        wait: "✓ 共享同一结果"
      units:
        - symbol: "src/cache/group.py#_Call"
          gist: "同键请求共用的等待单：一个完成事件加一个结果槽"

# 亮点卡必配：平庸死法 vs 本仓破局巧思与真实代价（诚实标 [有据：出处] 或 [推演]）
tradeoff:
  naive_label: "平庸/直觉做法：没命中缓存就各自查库，或抢锁失败后 sleep 轮询"
  naive: "各自查库瞬间把连接池打满；抢锁轮询会让 499 个请求空睡几十毫秒，尾延迟毛刺极大。"
  pick_label: "本仓破局巧思：进程内同键事件合并 [有据：src/cache/group.py 注释]"
  pick: "后来者挂进内存事件单，结果回来零延迟广播。<b>真实代价</b>：① 领头请求慢则同批跟着等；② 只合并单进程内并发。"

# 亮点卡必配：2 道面试防断点追问（务必闭合 <a href="atlas://...">名称</a>！）
quizzes:
  - q: "追问 1（异常边界）：如果领头查库的第 1 个请求抛异常挂了，后面等着的 499 个请求会永久卡死吗？"
    a: "不会卡死。看 <a href=\"atlas://src/cache/group.py#Group.do\">Group.do</a> 的 `finally` 块：不论成功还是抛错都会置位完成事件并摘除 `'sku:42'`，防止死锁。"
  - q: "追问 2（数据安全）：500 个请求拿到的是同一个返回对象引用，业务方直接改字典字段会出什么事？"
    a: "会把同批另外 499 个请求手里的数据一起改脏，所以返回对象必须视为只读或按需浅拷贝。"

# 全卡标配（主骨架与亮点卡均填写！）：改代码入口与避坑红线
brief:
  where: "合并主逻辑看 <a href=\"atlas://src/cache/group.py#Group.do\">Group.do</a>；等待单结构看 <a href=\"atlas://src/cache/group.py#_Call\">_Call</a>。"
  pitfalls: "① 合并 key 必须带权限/租户前缀防串数据；② 返回共享引用严禁原地修改。"
```

## 四、一键编译与校验命令

- **Builder 子代理单卡自检**：
  `codeatlas card compile <tmp>/specs/<card-id>.yaml -r <repo>`
  （编译器会自动校验：最小符号单位存在且非整份大文件、`in`/`out` 是对象框而不是句子、值里没夹中文、`steps[].match` 能在源码里找到、`reads`/`writes` 都是框里的字段、至少 2 帧含 `patch`/`append`/`badge` 动态变化、HTML `<a href="atlas://...">...</a>` 完整闭合、Chrome 真实几何零重叠！）
- **主代理全量落库 + 自动建漫游 + 构建站点**：
  ```bash
  codeatlas card compile <tmp>/specs -r <repo> --apply --tour
  codeatlas build -r <repo>
  ```
