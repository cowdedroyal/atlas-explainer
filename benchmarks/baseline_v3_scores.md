# 架构理解盲测基线报告（v3 卡片闭卷测试）

> 测试时间：2026-11-25
> 测试协议（严格双盲）：
> 1. **盲出题**：两路全新子代理仅读源码与 `docs/`（严禁读取 `.codemap/`），各出 8 题 + 源码级评分标准（4 个维度 × 2 题 × 2 分 = 16 分/仓）。
> 2. **闭卷作答**：用 `reading.mjs` 导出两仓现有 12 张 v3 卡片的完整逐帧文字稿；两路全新“失忆”子代理**仅读文字稿**作答（严禁触碰源码、严禁用预训练记忆脑补，未提及一律标「卡片未提及」）。
> 3. **严格评分**：两路独立评分员逐题按 `0 / 1 / 2` 分对照 Rubric 打分。

## 总览对比

| 理解维度（每仓满分 4 分） | `scrapy` v3 基线 | `openai-agents-python` v3 基线 | 双仓合计（满分 8 分） |
|---|---:|---:|---:|
| **P1 — 白板数据流** | 2 / 4 | 2 / 4 | **4 / 8 (50.0%)** |
| **P2 — 100 行骨架与失效边界** | 0 / 4 | 0 / 4 | **0 / 8 (0.0%)** |
| **P3 — Why B not A 设计取舍** | 0 / 4 | 1 / 4 | **1 / 8 (12.5%)** |
| **P4 — 指挥 Code Agent 与硬契约** | 2 / 4 | 2 / 4 | **4 / 8 (50.0%)** |
| **总分** | **4 / 16 (25.0%)** | **5 / 16 (31.3%)** | **9 / 32 (28.1%)** |

---

## 1. `scrapy` 逐题基线得分（4 / 16）

题目与 Rubric 见 [scrapy_quiz.md](./scrapy_quiz.md)。

| 题号 | 维度 | 得分 | 命中要点 | 暴露出的卡片盲区 |
|---|---|---:|---|---|
| Q1 | P1 白板数据流 | **1/2** | 洋葱进出序（升序 `process_request` / 降序 `process_response`）、返 `Request` 重新入队、异常走 `process_exception`。 | 漏了 `process_request` 返回 `Response` 短路后仍走全段 `process_response`、`process_response` 返 `Request` 中断外层链、`process_exception` 方向与返 `Response` 后继续走 `process_response`。 |
| Q2 | P1 白板数据流 | **1/2** | `Scraper` 调用链与 `isinstance(output, Request)` 分流、`itemproc_size`、`Request` 并发参数。 | 漏了 Spider MW 方向与 `_evaluate_iterable` 惰性求值、`CONCURRENT_ITEMS`、迭代中途异常恢复；`_remove_request` 时机表述有误导（写成“下载一完成”而非等 `enqueue_scrape` + Item Pipeline 全完成）。 |
| Q3 | P2 骨架边界 | **0/2** | 列出五路空闲检测。 | **触 0 分红线**：把 `DupeFilter`、下载器中间件链、`Item Pipeline` 错归入第一圈核心骨架；未讲清删 `inprogress` 与删 `itemproc_size` 各自防的具体竞态窗口。 |
| Q4 | P2 骨架边界 | **0/2** | 仅复述 `CallLaterOnce` 每 tick 一次、`heartbeat` 每 5s 补调度。 | 两个失效分析全未提及：同步递归触发 `RecursionError` / 饿死单线程 I/O；删 `heartbeat` 在 `has_pending=True & next_request=None`、`RESPONSE_MAX_ACTIVE_SIZE` 背压停摆、`DontCloseSpider` 下永久卡死。 |
| Q5 | P3 Why B not A | **0/2** | 仅陈述 Retry/Redirect 回流入队事实及 `skip_dupefilter_once` 逃生阀。 | 完全未对比“原地等待重发（方案 A）”，漏掉释放槽位/跨域 `Slot` 隔离/优先级与中间件复用；漏掉 `meta` 浅拷贝污染（`_STAMPED_SLOT_META_KEY`）与 `download_async` 内联旁路代价。 |
| Q6 | P3 Why B not A | **0/2** | 仅提到 `-priority`、`mqs/dqs` 与 `DownloaderAwarePriorityQueue` 名字。 | 漏掉默认 LIFO（DFO）控前沿内存、多域名防队头阻塞、`dqs+mqs` 混合兜底；漏掉 `CONCURRENT_REQUESTS_PER_IP` 抛 `ValueError`、破坏跨域名优先级、不可序列化请求重启静默丢失等全部代价。 |
| Q7 | P4 指挥 Agent | **1/2** | 选对 Downloader MW、排除 Spider 回调、严禁阻塞单 reactor、用 `copy + skip_dupefilter_once`。 | 漏掉排除 Spider MW / Download Handler 的理由、精确 order 相对位置、内联 `await Request` 重入中间件链死锁、单飞合并 `Task`/`Deferred` 防雪崩、`process_response` 禁返 `None`。 |
| Q8 | P4 指挥 Agent | **1/2** | 知道 `fingerprint()` + `X-Tenant-Id`、`DiskDupeFilter` + `JOBDIR`、去重收口在 `Scheduler.enqueue_request`、指纹禁混时间戳/id。 | 错指修改内部 `scrapy/utils/request.py` 而非公开配置 `REQUEST_FINGERPRINTER_CLASS` / `DUPEFILTER_CLASS`；漏掉 Header 必须早于 Downloader MW 写入、禁 Python `hash()`、自定义 Scheduler 须声明 `supports_skip_dupefilter_once`、`JOBDIR` 禁 lambda/闭包回调。 |

---

## 2. `openai-agents-python` 逐题基线得分（5 / 16）

题目与 Rubric 见 [openai_agents_quiz.md](./openai_agents_quiz.md)。

| 题号 | 维度 | 得分 | 命中要点 | 暴露出的卡片盲区 |
|---|---|---:|---|---|
| Q1 | P1 白板数据流 | **1/2** | `prepare_input_with_session`、单轮 `ModelResponse → ProcessedResponse → ToolCallOutputItem`、4 种 `NextStep*`、跨轮拼装与 `created_by` 剥离、turn 边界去重持久化。 | 漏掉第 2 轮 `Handoff.input_filter` 带 `input_items` 时的双轨分流（模型可见 `new_step_items` vs Session `session_step_items`）、`HandoffCallItem`、`call_model_input_filter`。 |
| Q2 | P1 白板数据流 | **1/2** | `NextStepInterruption`、`ToolApprovalItem` 存 `_context._approvals` 且 `to_input_item()` 抛异常不进模型、`is_resumed_state=True` 保轮次与历史。 | 漏掉恢复入口先跑 `resolve_interrupted_turn` 不先调 LLM、同轮免审批 `read_order` 暂停前已执行、拒绝时合成带拒绝文案的 `ToolCallOutputItem` 补齐 `call_id` 配对。 |
| Q3 | P2 骨架边界 | **0/2** | 列出 7 个真实外围模块、部分说明 `created_by` 剥离与字段不匹配。 | **触 0 分红线**：把外围 `Session`/`RunState` 错划进核心骨架，反而把核心 `Handoff` 划成外围；完全缺失 `AgentToolUseTracker`/`reset_tool_choice` 防死循环、缺失 `drop_orphan_function_calls` 与孤立 reasoning 清理故障。 |
| Q4 | P2 骨架边界 | **0/2** | 仅提到 `_context` 存 `approvals`/`usage`、`Session` 与 `previous_response_id` 互斥。 | 完全缺失 `RunContextWrapper` 本地 DI 隔离边界（绝不发 LLM / `RunState` 密钥泄漏风险）、`A→B→C` 护栏首尾作用域、`output_guardrails` 与服务端会话混用抛 `UserError` 的根本原因。 |
| Q5 | P3 Why B not A | **1/2** | 列出 3 项代码级映射/剥离/不支持形状抛 `UserError` 的代价。 | 缺失“为何选 Responses API Item 而非 Chat Completions/最小交集 IR”的核心取舍论证；漏掉 `FAKE_RESPONSES_ID` 泄漏核心追踪器、`ChatCmplStreamHandler`、`strict_feature_validation` 等典型代价。 |
| Q6 | P3 Why B not A | **0/2** | 全题卡片未提及。 | 整套卡未出现 `Agent.as_tool()`，完全缺失 `Handoff` vs `as_tool()` 控制权取舍及多 Handoff 忽略、`input_filter` 与服务端会话冲突、护栏与 sticky 审批跨 Agent 边界陷阱。 |
| Q7 | P4 指挥 Agent | **1/2** | 准确指出实现 `Model` + `ModelProvider` + `MultiProvider` + `RunConfig` 不改 `Runner`，给出部分统一输出与 `call_id` 关联不变量。 | 漏掉 `MultiProviderMap.add_provider`、流式必须以 `ResponseCompletedEvent` 收尾、`call_id` 全局唯一不可复用（否则 `ModelBehaviorError`）、`handoffs` 转工具契约、`ModelTracing` 脱敏不变量。 |
| Q8 | P4 指挥 Agent | **1/2** | 知道 4 方法 `Session` 协议、`pop_item` 回滚最近一条、与 `previous_response_id` 互斥、turn 边界去重与偏移防重。 | 漏掉 `get_items(limit)` 最近 N 条正序语义、`wrapper` 须 4 方法全量声明（`_session_accepts_wrapper`）、`session_input_callback`、`rewind_session_items` 联动、与 `OutputGuardrail`/取消安全的落盘时机契约。 |

---

## 双仓高度一致的 4 个根因结论（直接指导包 B 改版）

1. **「稻草人对比」毁掉了 Pillar 3（1/8 分）**：旧 skill 教模型找“只有一个 URL 字符串”这种卡通稻草人，而不是对比**真实可行的工程备选方案**（如「回流入队 vs 原地重试」「槽位感知 LIFO vs 全局 FIFO」「Responses Item vs Chat Completions」「Handoff vs `as_tool()`」），且几乎不讲所选方案的**真实代价与不兼容项**。
2. **「只报名词不讲删掉会怎么死」毁掉了 Pillar 2（0/8 分）**：卡片报出了 `CallLaterOnce`、`heartbeat`、`inprogress` 等名字，却没回答**「删掉这 10 行保护代码，具体会在什么场景下死循环 / 永久卡死 / 丢数据」**；并且两仓都把承重核心和可插拔外围划错了边界。
3. **「只演 Happy Path」压低了 Pillar 1（4/8 分）**：缺短路折返、缺中断恢复首步、缺异常/拒绝后的历史合法性修复、缺关键边界的双轨分流。
4. **「只指接口名不给生产红线」压低了 Pillar 4（4/8 分）**：卡片经常指向内部函数而非官方公开配置/扩展点，且漏掉了最容易让 Coding Agent 踩坑的**致命契约**（重入死锁、去重早于下载中间件、流式终止事件、`call_id` 不可复用、`limit` 排序语义等）。
