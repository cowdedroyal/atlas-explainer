# Scrapy 架构理解盲测卷与评分标准

> 出题规则：仅基于 `d:\workspace\scrapy\scrapy\` 与 `d:\workspace\scrapy\docs\` 源码盲出，未接触任何 `.codemap/` 卡片。
> 评分总分：8 题 × 2 分 = 16 分（4 个维度各 2 题 × 2 分 = 4 分）。

## 题目（盲测卷，不含答案）

### Pillar 1 — 白板数据流（Whiteboard Data Flow）

**Q1. Downloader Middleware 链的双向折返、短路与重新入队**

假设 Scrapy 按优先级从小到大（靠近 Engine → 靠近 Downloader）注册了三个 Downloader Middleware：`M1(100)`、`M2(500)`、`M3(700)`。当一个已调度的 `Request` 从 `Scheduler` 取出并进入下载流程后，请分别在白板上追踪以下三种场景下对象的流转路径、各中间件钩子的调用顺序，以及最终去向：
1. `M2.process_request()` 命中本地缓存，直接返回了一个 `Response` 对象；
2. 真实网络下载完成后，`M3.process_response()` 决定触发重试或重定向，返回了一个新的 `Request` 对象；
3. 底层 Download Handler 抛出网络异常，随后 `M2.process_exception()` 捕获该异常并返回了一个构造好的 `Response` 对象。

**Q2. Spider 回调混合输出流在 Scraper 边界的惰性消费、分流与生命周期闭合**

当一个下载完成的 `Response` 从 `Downloader` 返回给 `ExecutionEngine` 后，会交给 `Scraper` 处理。假设某 Spider 的回调是一个生成器（或异步生成器），依次 `yield` 了：`Item_1`、`Request_1`，随后在继续迭代时抛出了一个未捕获的业务异常。请追踪：
1. `Response` 进入 Spider 回调前、以及产出流离开回调后，分别经过哪些组件和中间件链（含顺序与惰性执行时机）？
2. `Item_1` 和 `Request_1` 在边界处如何分流，各自受什么并发控制约束？
3. 迭代中途抛出的异常如何被捕获、尝试恢复以及最终上报？
4. 原请求何时才会被 `ExecutionEngine` 标记为“处理完成”（从进行中集合移除）？如果 `Item_1` 正在异步写入数据库，原请求算完成吗？

### Pillar 2 — 100行核心骨架边界（Minimal Skeleton Boundary）

**Q3. 最小异步爬虫骨架的承重组件与空闲/关闭判定的崩溃边界**

如果要把 Scrapy 提炼为一个约 100 行的最小可运行异步爬虫骨架（只需支持：异步并发抓页、解析并跟进新链接、全部抓完后优雅退出），请指出：
1. 哪些核心组件/状态是**不可移除的承重骨架**，哪些属于**可插拔的工程扩展层**？
2. 在空闲检测（判定爬虫是否全部完成）与优雅关闭流程中，Scrapy 除了检查“调度队列为空”和“下载器无活跃请求”之外，还维护了引擎层的“进行中请求集合（inprogress）”以及 Scraper 层的“正在执行 Pipeline 的 Item 计数”。如果为了精简代码把这两项状态跟踪删掉，运行时会发生什么**具体的错误行为**？

**Q4. Engine 调度驱动机制（`CallLaterOnce` + 周期心跳 + 背压）的失效分析**

`ExecutionEngine` 从 `Scheduler` 拉取请求送往 `Downloader` 时，既没有使用 `while True` 死循环，也不是在 `crawl()` 里直接同步递归拉取，而是依赖三者的配合：合批异步触发器（`CallLaterOnce`）、周期性心跳（heartbeat）以及背压判定（`needs_backout`）。请分析如果把骨架过度简化，会出现什么**具体的运行时故障**：
1. 如果去掉“下一轮事件循环合批触发（`CallLaterOnce`）”，改为在 `crawl()` 或请求完成回调里**直接同步递归调用**下一批请求拉取逻辑，会发生什么？
2. 如果保留事件驱动的触发，但**彻底删掉周期性心跳（heartbeat）**，在什么真实场景下爬虫会永久卡死（stall/deadlock）或无法恢复？

### Pillar 3 — 设计取舍 Why B not A（Design Trade-offs）

**Q5. 为什么重定向/重试中间件选择“返回新 Request 回流 Scheduler”（方案 B），而不是“在中间件内部直接原地等待并重发”（方案 A）？**

在 Scrapy 中，无论是 `RetryMiddleware` 还是 `RedirectMiddleware`，遇到需要重试或重定向的响应/异常时，都不是在中间件方法内原地重新发起网络请求，而是返回一个新的 `Request` 对象交还引擎重新调度。
1. 请从并发槽位、域名隔离、优先级与中间件复用等角度，解释为什么 Scrapy 选择方案 B 而不是更直观的方案 A；
2. 方案 B 引入了哪些**真实的工程代价或局限性**？（请指出至少两个 Scrapy 源码或机制层面必须为此付出的额外处理或约束。）

**Q6. 为什么默认调度器选择“按下载槽位感知 + 优先级分桶 + 默认 LIFO + 内存/磁盘混合队列”（方案 B），而不是“单一全局 FIFO 队列”（方案 A）？**

Scrapy 默认调度器使用 `DownloaderAwarePriorityQueue` + 默认 `Lifo` 队列（普通请求 LIFO，起始请求单独 FIFO），并在启用 `JOBDIR` 时采用磁盘队列为主、内存队列兜底的混合架构。
1. 相比单一全局 FIFO（广度优先）队列（方案 A），方案 B 分别解决了哪几个核心系统瓶颈？
2. 方案 B 带来了哪些**明确的局限性、不兼容项或反直觉代价**？（请至少指出三点具体取舍。）

### Pillar 4 — 指挥 Code Agent 改代码（Directing a Coding Agent & Invariants）

**Q7. 需求：跨 Spider 的动态 Token 鉴权与 401 自动刷新重发**

你要指挥一个 Coding Agent 为项目新增跨 Spider 的动态鉴权能力：
- 所有发出的请求自动携带有效 `Authorization: Bearer <token>`；
- 当本地无 token 或收到 `401 Unauthorized` 响应时，异步请求 `https://auth.example.com/token` 获取新 token，并用新 token 自动重发原请求（最多重试 1 次）；
- 当高并发下同时有 16 个请求发现 token 失效时，只应发起 1 次获取 token 的请求，而不是 16 次并发雪崩。

请说明：
1. 你会指示 Agent 在**哪个架构层、哪个具体扩展点**实现？为什么要放在这一层，而**不应该**放在 Spider 回调、Spider Middleware 或 Download Handler 中？中间件优先级（order）需要考虑哪些相对位置？
2. 你必须在提示词中明确禁止 Agent 违反哪几条**核心架构不变量 / 契约（Invariants）**？如果违反会造成什么后果？

**Q8. 需求：按自定义 Header + 请求体做百万级持久化去重，且兼容 `JOBDIR` 断点续爬与自动重试**

你要抓取一个 GraphQL API：所有请求的 URL 都是同一个 `POST https://api.example.com/graphql`，区别仅在于请求体（JSON）和一个自定义请求头 `X-Tenant-Id`。你需要指挥 Coding Agent 改造去重机制，满足：
- 按 `(URL, method, body, X-Tenant-Id)` 联合去重（Scrapy 默认会忽略 Header）；
- 支撑百万级请求且控制内存占用，同时支持 `JOBDIR` 断点续爬；
- `RetryMiddleware` 触发的重试请求必须能正常重发不被去重丢弃，但由该请求解析派生出的后续新请求仍须正常去重。

请说明：
1. 你会指示 Agent 修改或组合**哪些具体扩展点与配置项**？为什么**不应该**在 Downloader Middleware 里手写去重，也不应该直接覆写 `RFPDupeFilter.request_fingerprint()`？
2. 你必须要求 Agent 严守哪几条**核心架构不变量 / 契约**（特别是关于去重时机、指纹稳定性、重试放行语义与持久化序列化）？

---

## 评分标准（Rubric，每题 0/1/2 分）

### Q1 评分标准（Downloader Middleware 双向数据流）
- **2分要点**：
  1. `process_request` 升序（`M1→M2→M3`），`process_response` 与 `process_exception` 降序（`M3→M2→M1`）（`scrapy/core/downloader/_middleware.py`）。
  2. 场景 1：`M2.process_request` 返回 `Response` 短路 `M3.process_request` 与底层下载，但仍从头走完 `M3→M2→M1` 的 `process_response` 链。
  3. 场景 2：`M3.process_response` 返回 `Request` 立即中止响应链（跳过 `M2/M1`），由 `ExecutionEngine._handle_downloader_output` → `crawl()` → `Scheduler.enqueue_request` 重新调度去重。
  4. 场景 3：异常走 `M3→M2` 的 `process_exception`；`M2` 返回 `Response` 终止异常链（不走 `M1.process_exception`），随后该 `Response` 进入完整 `M3→M2→M1` 的 `process_response` 链。
- **1分标准**：理解洋葱模型与回流调度，但漏掉场景 1 仍走 `M3.process_response` 或场景 3 仍走 `process_response` 等关键细节。
- **0分红线**：混淆进出顺序、认为短路后完全不走 `process_response`，或认为返回 `Request` 在下载器内原地重发。

### Q2 评分标准（Scraper 边界的混合输出流与生命周期）
- **2分要点**：
  1. `Response` 经 `SpiderMiddlewareManager` 升序 `process_spider_input` 进入回调；回调生成器被降序 `process_spider_output` 包装为 `_evaluate_iterable` 惰性消费（`scrapy/core/_scraper.py`, `scrapy/core/_spidermw.py`）。
  2. `handle_spider_output_async` 受 `CONCURRENT_ITEMS` 并发上限控制分流：`Request_1` 走 `engine.crawl()` 回 `Scheduler`；`Item_1` 走 `ItemPipelineManager.process_item_async` 并维护 `scraper.slot.itemproc_size`。
  3. 迭代中途异常被 `_evaluate_iterable` 捕获并交 `_process_spider_exception` 尝试恢复，未恢复则穿透交 `Scraper._handle_spider_error` 上报 `spider_error`。
  4. `engine._slot.inprogress` 在 `_handle_downloader_output`（含 `enqueue_scrape` 及所有产出 Item Pipeline）结束后才 `_remove_request`，因此 `Item_1` 异步落库时原请求**不算完成**。
- **1分标准**：答对主干分流与 `CONCURRENT_ITEMS`，但漏掉惰性求值/异常恢复机制或误判原请求完成时机。
- **0分红线**：认为 Item 回 `Scheduler`、回调刚返回即算原请求完成，或颠倒两种中间件位置。

### Q3 评分标准（最小核心骨架边界与空闲/关闭崩溃）
- **2分要点**：
  1. 准确切分承重骨架（事件循环 + `ExecutionEngine` + 最小 `Scheduler` + 最小 `Downloader`/Handler + 最小 `Scraper`/回调分发）vs 可插拔扩展层（Middlewares、`DupeFilter`、`ItemPipeline`、`Extensions`、`Signals`、`Stats`、`JOBDIR`）。
  2. 删 `engine._slot.inprogress`：请求出队未进下载器或下载完在回调解析期间，`scheduler` 空且 `downloader.active` 空 → `spider_is_idle()` 误判空闲提前关闭、丢失后续链接。
  3. 删 `scraper.slot.itemproc_size`：回调已结束或 `start()` 直接产出 Item 仍在异步 Pipeline 落库时误判空闲，提前关闭 Pipeline 连接池/文件句柄导致丢数据或报错。
- **1分标准**：分清骨架与扩展、知道会提前退出，但未能区分 `inprogress` 与 `itemproc_size` 各自防的具体竞态窗口。
- **0分红线**：把中间件/Pipeline 算作不可缺骨架，或认为队列空+下载器空即可安全退出。

### Q4 评分标准（`CallLaterOnce` + `heartbeat` + 背压失效分析）
- **2分要点**：
  1. 去掉 `CallLaterOnce` 改同步递归：同步返回缓存或大量 yield 触发深层调用栈 **`RecursionError`**、霸占单线程事件循环**饿死 I/O 与定时器**、失去同 tick 合批去重（`scrapy/utils/reactor.py`, `scrapy/core/engine.py`）。
  2. 删 `heartbeat`（`_SLOT_HEARTBEAT_INTERVAL = 5.0`）的永久卡死场景（至少命中核心 2 项之一）：(a) 调度器 `has_pending_requests=True` 但 `next_request()` 暂返回 `None` 时无完成事件唤醒导致永久死锁；(b) `RESPONSE_MAX_ACTIVE_SIZE` 内存背压停摆后需心跳重入 `needs_backout` → `_size_stall_ended`（触发 GC/超时放行）恢复；(c) `spider_idle` 抛 `DontCloseSpider` 后需心跳再次巡检。
- **1分标准**：只答对一半或只泛泛说性能变差未点出具体死锁/栈溢出机理。
- **0分红线**：认为 `heartbeat` 是发 HTTP keep-alive 包，或认为事件驱动绝不会卡死。

### Q5 评分标准（Why B not A：重试/重定向回流 Scheduler vs 原地重发）
- **2分要点**：
  1. Why B 优于 A（≥3 维）：释放并发槽位不占死名额、跨域重定向按新域名 `Slot` 隔离并发与延迟、复用优先级（`RETRY_PRIORITY_ADJUST=-1` / `REDIRECT_PRIORITY_ADJUST=+2`）与去重、完整重走 `DownloaderMiddleware`（Offsite/Robots/Cookies/Proxy）。
  2. B 的真实代价（≥2 点）：(a) 回流与去重冲突，须引入 `skip_dupefilter_once`（历史 `dont_filter=True` 会污染派生请求）；(b) `request.meta` 浅拷贝污染（须引入 `_STAMPED_SLOT_META_KEY` 区分自动/手写槽位）；(c) 失去同步协程上下文，迫使 `download_async` 另写内联 `while True` 旁路并绕过 Scheduler/DupeFilter。
- **1分标准**：答清 Why B 好处，但未指出具体结构性代价。
- **0分红线**：认为回流只是解耦好看，或误以为重试/重定向在 Downloader 内原地重发。

### Q6 评分标准（Why B not A：DownloaderAware + LIFO + 混合队列 vs 单一全局 FIFO）
- **2分要点**：
  1. Why B 解决 3 个瓶颈：默认 LIFO（DFO）压低前沿队列内存峰值并更早产出详情页（起始请求独立 FIFO）；`DownloaderAwarePriorityQueue` 消除慢域名队头阻塞、优先弹最空闲 slot；`JOBDIR` 下 `dqs` + `mqs` 混合兼顾持久化与不可序列化请求兜底。
  2. B 的明确代价（≥3 点）：不支持 `CONCURRENT_REQUESTS_PER_IP`（直接抛 `ValueError`）；破坏跨域名严格全局优先级；不可序列化请求降级 `mqs` 重启后静默丢失且与 `ScrapyPriorityQueue` 的 `JOBDIR` 格式不兼容；DFO 易陷深树需配 `DepthMiddleware`。
- **1分标准**：答出 DFO 与多域名均衡动机，但仅答出 ≤1 点代价。
- **0分红线**：误以为 Scrapy 默认 FIFO，或认为仍保证跨域名严格全局优先级 / lambda 回调可持久化。

### Q7 评分标准（指挥 Code Agent：动态 Token 鉴权与 401 刷新）
- **2分要点**：
  1. 选自定义 **Downloader Middleware**（`process_request` 注入 + `process_response` 拦 401 重发 + `from_crawler`）；解释不放 Spider 回调（跨 Spider 重复且 401 被 `HttpErrorMiddleware` 拦）、不放 Spider MW（`process_spider_input` 不可返回 Request）、不放 Download Handler（禁止 `await Request` 抛 `RuntimeError`）；说明相对 `RetryMiddleware`/`RedirectMiddleware`/`HttpCacheMiddleware` 的 order 位置。
  2. 核心不变量（≥3 条，必含 1 或 2）：(1) 内联 `await Request` 取 Token 会重入下载中间件链，须打跳过标记防死锁且不设业务 callback；(2) 缓存进行中的 `Task`/`Deferred`（或异步锁）防 16 路并发雪崩；(3) 401 重发须拷贝请求、限制重试次数并设 `meta["skip_dupefilter_once"]=True` 防被去重丢弃；(4) 严禁同步阻塞库 + `process_response` 严禁返回 `None`。
- **1分标准**：选对层但漏掉防重入死锁、合并并发 Task 或跳过 DupeFilter 等关键不变量。
- **0分红线**：在 Download Handler 内 `await Request`、用同步 `requests`、在 Spider MW 返回 Request，或忽略去重/死锁。

### Q8 评分标准（指挥 Code Agent：自定义持久化去重与契约保护）
- **2分要点**：
  1. 组合 **`REQUEST_FINGERPRINTER_CLASS`**（`fingerprint(request, include_headers=["X-Tenant-Id"])` + 规范化 JSON body）+ **`DUPEFILTER_CLASS = scrapy.dupefilters.DiskDupeFilter`**（SQLite WAL + `JOBDIR`）；解释不在 Downloader MW 做去重（已入队占内存/磁盘且破坏调度语义）也不覆写已废弃的 `RFPDupeFilter.request_fingerprint()`。
  2. 核心不变量（≥3 条，必含 1 和 3）：(1) 去重发生在 `DownloaderMiddleware` **之前**，`X-Tenant-Id` 必须在 Spider 或 Spider MW 阶段写入；(2) 指纹必须跨进程确定性 `bytes`（禁 Python `hash()`）；(3) 遵守 `skip_dupefilter_once` 一次性放行重试不污染派生请求（自定义 Scheduler 须声明 `supports_skip_dupefilter_once = True`）；(4) `JOBDIR` 下 `callback` 须为 Spider 实例方法（禁 lambda/闭包防降级丢请求）。
- **1分标准**：知道用 `REQUEST_FINGERPRINTER_CLASS` + 持久化存储，但漏掉去重时机早于 Downloader MW 或 `skip_dupefilter_once` 重试放行语义。
- **0分红线**：在 Downloader MW 注入 `X-Tenant-Id` 或做去重、用 `hash()` 做持久化指纹、或直接设 `dont_filter=True` 导致派生请求免去重。
