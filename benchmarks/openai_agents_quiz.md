# `openai-agents-python` 架构理解盲测卷与评分标准

> 出题规则：仅基于 `d:\workspace\openai-agents-python\src\` 与 `d:\workspace\openai-agents-python\docs\` 源码盲出，未接触任何 `.codemap/` 卡片。
> 评分总分：8 题 × 2 分 = 16 分（4 个维度各 2 题 × 2 分 = 4 分）。

## 题目（盲测卷，不含答案）

### Pillar 1 — 白板数据流（Whiteboard Data Flow）

**Q1（多轮工具调用 + Handoff 的回合数据流追踪）**
假设调用 `await Runner.run(triage_agent, "帮我查订单 10086 并转给退款专员")`，并配置了本地 `Session`：
- 第 1 轮：`triage_agent` 的模型返回一个本地 `FunctionTool` 调用 `lookup_order`；
- 第 2 轮：模型收到工具结果后，返回一个指向 `refund_agent` 的 handoff 调用（该 `Handoff` 配置了自定义 `input_filter`，且在返回的 `HandoffInputData` 中显式设置了 `input_items`）；
- 第 3 轮：`refund_agent` 输出最终文本答复。

请在白板上端到端追踪这 3 轮中核心数据结构的变化过程：
1. 原始字符串输入如何转成模型可读输入，单轮内从模型返回到执行副作用经历了哪些关键中间对象与状态转换（含最终决定下一轮走向的 `NextStep*` 分支类型）？
2. 每次循环结束后，下一轮的模型输入列表是如何由已有状态拼装出来的？
3. 在第 2 轮配置了带 `input_items` 的 `Handoff.input_filter` 时，**传给下一个 Agent 的模型输入**与**写入 Session / 暴露给 `RunResult.new_items` 的历史记录**是如何分流维护的？

**Q2（Human-in-the-Loop 审批中断与恢复数据流）**
假设一个 Agent 配置了两个本地 `FunctionTool`：`read_order`（无需审批）和 `issue_refund`（`needs_approval=True`）。在某一轮中，模型**同时**发起了对 `read_order` 和 `issue_refund` 的两次工具调用。
请追踪从触发暂停、序列化保存、人工做出审批决策（分别说明「批准」与「拒绝」两条路径），到重新调用 `Runner.run(starting_agent, state)` 恢复执行的完整数据流：
1. 暂停发生时，运行时产生了哪些核心对象？已经执行完的 `read_order` 结果与待审批的 `issue_refund` 分别处于什么状态？
2. 人工通过 `result.to_state()` 拿到 `RunState` 并调用 `state.approve(...)` / `state.reject(...)` 时，审批决策实际保存在什么位置？`ToolApprovalItem` 在后续拼装模型输入时会被发给 LLM 吗？
3. 调用 `Runner.run(starting_agent, state)` 恢复后，第一件事是立刻重新请求 LLM 还是先走其他路径？若人工**拒绝**了 `issue_refund`，SDK 如何保证下一轮发给 LLM 的消息历史仍然合法？

### Pillar 2 — 100行核心骨架边界（Minimal Skeleton Boundary）

**Q3（最小可运行骨架 vs 外围扩展，以及“伪装成杂项”的承重件）**
假如你要将 `openai-agents-python` 剥离为一个约 100 行的最小可用核心运行时（仅保留：多轮 LLM 循环、本地函数工具调用、Agent 间 Handoff、结构化最终输出）：
1. 请列出哪些模块/抽象属于**不可删减的承重骨架**，哪些子系统属于**外围扩展或可选基础设施**（至少举出 5 个仓库内真实存在的外围模块）？
2. 下面两个机制常被初学者误以为是“可选的便利杂项”，请分别说明如果将它们从核心循环中删掉，在真实运行中会触发什么**具体且可复现的故障**：
   - (a) 工具使用追踪与 `tool_choice` 重置机制（`AgentToolUseTracker` / `reset_tool_choice`）；
   - (b) `RunItem` 到模型输入项的转换与孤立调用清理层（如 `_output_item_to_input_item` / `run_items_to_input_items` / `drop_orphan_function_calls`）。

**Q4（运行时隔离边界：Local Context 与 Guardrails 的生效范围）**
请剖析 `openai-agents-python` 运行时中两条常被误解的架构边界：
1. **Local Context vs LLM Context**：调用 `Runner.run(..., context=my_ctx)` 时，`RunContextWrapper` 被传递给工具、钩子、Guardrail 和 Handoff。请问 `my_ctx` 是否会被序列化发送给 LLM？`RunContextWrapper` 自身还承载了哪些由 SDK 维护的运行时状态？如果在多 Agent 协作或 `RunState` 序列化场景中混淆了这条边界，会引发什么问题？
2. **Guardrails 执行边界**：在 `Agent A -> (handoff) -> Agent B -> (handoff) -> Agent C` 的链路中，`input_guardrails`（包括 `run_in_parallel=True` 与 `False`）和 `output_guardrails` 分别在什么时机、针对哪个 Agent 生效？如果开发者尝试在开启 `conversation_id` / `previous_response_id` 的同时配置 `output_guardrails`，SDK 会如何处理，为什么？

### Pillar 3 — 设计取舍 Why B not A（Design Trade-offs）

**Q5（规范内部线协议：为何选择 Responses API Item 模型而非 Chat Completions 或自定义中间 IR）**
在 `openai-agents-python` 中，从 `Runner` 主循环、`RunItem`、`Model` 抽象接口、`Session` 到 `RunState`，全链路都以 **OpenAI Responses API 的 Item / Event 类型**作为规范内部数据格式，而 `OpenAIChatCompletionsModel` 则在适配器边界做双向格式转换。
请回答：
1. **Why B not A**：为什么 SDK 选择以 Responses API Item 为内部规范格式（方案 B），而不是以更通用的 Chat Completions `messages` 列表或一套完全供应商中立的最小交集自定义 IR 为核心（方案 A）？
2. **方案 B 的具体代价与泄漏抽象**：请结合代码库现实，指出至少 3 个因为方案 B 而引入的真实工程代价、兼容补丁或能力降级。

**Q6（多 Agent 编排：Handoff 控制权转移 vs `Agent.as_tool()` 层级委派）**
SDK 同时提供了两种 LLM 驱动的多 Agent 协作原语：**Handoff**（暴露为 `transfer_to_<agent>` 工具调用，触发外层循环切换 `current_agent`）与 **`Agent.as_tool()`**（将子 Agent 包装成 `FunctionTool`，内部启动嵌套 `Runner.run`）。
请从架构取舍角度分析：
1. **Why B not A**：在已经可以通过 `Agent.as_tool()` 把子 Agent 当普通工具调用的前提下，为什么还需要把 Handoff 设计为“通过工具调用触发控制权与对话历史移交”的一等公民？
2. **Handoff 方案的具体局限与边界代价**：请结合代码库实现，指出 Handoff 在单轮并发、历史隔离/脱敏、与服务端会话协同、以及审批/护栏作用域上的具体限制或陷阱。

### Pillar 4 — 指挥 Code Agent 改代码（Directing a Coding Agent & Invariants）

**Q7（接入非 OpenAI 协议的私有 LLM 后端）**
你需要指挥一个 Coding Agent 为团队内部的私有大模型服务（使用自定义 HTTP/gRPC JSON 协议，**不兼容** OpenAI API）接入 `openai-agents-python`，使得业务代码只需写 `Agent(model="corp/internal-v2")`，就能无缝复用 `Runner.run()`、`Runner.run_streamed()`、函数工具、Handoff、HITL 审批与 Tracing，**且不允许修改 `Runner` 或主循环代码**。
请写明你会如何给 Coding Agent 下达架构级指令：
1. **精确改动层与注册点**：Coding Agent 应该实现哪些核心接口/类、覆写哪些方法，并通过哪一层的路由机制把 `"corp/"` 前缀接入运行配置？
2. **不可违背的核心不变量（Invariants）**：列举至少 4 条该自定义模型实现**绝对不能违反**的契约（涵盖输入/输出格式、流式终止事件、工具 `call_id` 生命周期与 Tracing 数据脱敏等），并说明违反后的后果。

**Q8（实现生产级自定义分布式 Session 存储）**
你需要指挥一个 Coding Agent 基于 Redis / PostgreSQL 实现一个生产级自定义 `Session` 后端，接入 `Runner.run(..., session=...)`，要求支持 `SessionSettings(limit=...)` 历史窗口、HITL 暂停恢复、`OutputGuardrail` 安全落盘，并能按需读取 `RunContextWrapper` 中的租户信息实现多租户隔离，**且不允许修改 `Runner` 或 `session_persistence.py`**。
请写明你会如何给 Coding Agent 下达架构级指令：
1. **精确实现接口与扩展点**：Coding Agent 应实现哪个协议/接口及哪些方法？如果想在存储方法里拿到 `RunContextWrapper` 或自定义历史合并策略，分别应遵循什么接入方式？
2. **不可违背的核心不变量（Invariants）**：列举至少 4 条必须严格遵守的契约（涵盖 `limit` 顺序语义、`pop_item` 的回滚语义、与服务端会话参数的互斥性、写操作取消安全与落盘时机边界等）。

---

## 评分标准（Rubric，每题 0/1/2 分）

### Q1 评分标准（多轮工具调用 + Handoff 数据流）
- **2分要点**：
  1. 原始 `str` 经 `prepare_input_with_session` / `ItemHelpers.input_to_new_input_list` 转为 `list[TResponseInputItem]`；`AgentRunner._run_impl` 在 `while True` 循环调 `Model.get_response` -> `ModelResponse` -> `process_model_response` 分类为 `ProcessedResponse`（`ToolCallItem` / `HandoffCallItem` / `MessageOutputItem`）-> 执行副作用分别返回 `NextStepRunAgain`、`NextStepHandoff(new_agent=refund_agent)`、`NextStepFinalOutput`。
  2. 跨轮拼装：`_prepare_turn_input_items` 合并 `original_input` + `run_items_to_input_items(generated_items)`（去重规范化 + `call_model_input_filter`）。
  3. 带 `input_items` 的 `Handoff.input_filter` 双轨分流：`SingleStepResult` 将 `session_step_items = list(filtered.new_items)` 留给 Session/`RunResult.new_items`，而将 `new_step_items = list(filtered.input_items)` 给下一轮模型输入 `generated_items`。
- **1分标准**：答对主循环与 `NextStep*` 切换，但漏掉 `HandoffInputData.input_items` 与 `session_step_items` 分流或未说清 `RunItem -> TResponseInputItem` 转换。
- **0分红线**：认为 Handoff 递归调用新 `Runner.run` 或模型直接收发 `RunItem` 对象。

### Q2 评分标准（HITL 审批中断与恢复数据流）
- **2分要点**：
  1. 同轮混合调用：`read_order` 正常执行产出 `ToolCallOutputItem`，`issue_refund` 不执行并生成 `ToolApprovalItem` 进 `interruptions`，返回 `NextStepInterruption` 提前结束运行并保存 `_last_processed_response`/`generated_items`/`model_responses`。
  2. `result.to_state()` 构造 `RunState`；`approve`/`reject` 写入 `RunContextWrapper._approvals`（`_ApprovalRecord`）；`ToolApprovalItem` 在 `run_item_to_input_item` 显式返回 `None`，绝不发给 LLM。
  3. `Runner.run(starting_agent, state)` 恢复时**不立即调 LLM**，先走 `resolve_interrupted_turn` 结算中断回合（跳过已完成的 `read_order`）；拒绝时合成带拒绝文案的 `ToolCallOutputItem` 补齐 `call_id` 配对再以 `NextStepRunAgain` 进入下一轮。
- **1分标准**：知道 `to_state/approve/reject` 流程和拒绝返消息，但漏掉 `resolve_interrupted_turn` 不先调 LLM、`ToolApprovalItem` 不入模或 `_approvals` 存放位置。
- **0分红线**：认为阻塞协程等待人工、恢复先调 LLM 重生成工具调用、把 `ToolApprovalItem` 发给 LLM 或拒绝直接抛异常不补 output。

### Q3 评分标准（100行核心骨架边界与承重件故障分析）
- **2分要点**：
  1. 准确切分承重骨架（`Agent`、`Runner`/回合解析 `NextStep*`、`Model`/`ModelProvider`、`FunctionTool`、`Handoff`、`RunItem`/`TResponseInputItem` 转换、`AgentOutputSchemaBase`、`RunContextWrapper`）vs 至少 5 个真实外围模块（`tracing`、`voice`、`realtime`、`mcp`、`sandbox`、`guardrail`、`memory`、`run_state`、`extensions`）。
  2. 删 `AgentToolUseTracker`/`reset_tool_choice`：配置 `tool_choice="required"` 或指定工具名时，工具返回后不重置 `tool_choice` 导致无限循环直至 `MaxTurnsExceeded`。
  3. 删 `RunItem -> input` 转换与 `drop_orphan_function_calls`：回放只读字段（`created_by`/reasoning `id`/`status=None`）报 API 校验错、`ToolApprovalItem` 非法入模、孤立 `function_call` 或孤立 `reasoning` item 被 Responses API 拒绝。
- **1分标准**：骨架划分对且答对两项承重件故障之一。
- **0分红线**：把外围模块算承重骨架，或无法解释 `reset_tool_choice` 防死循环。

### Q4 评分标准（Local Context 与 Guardrails 的运行时边界）
- **2分要点**：
  1. `RunContextWrapper.context` **绝不**自动发给 LLM（仅本地依赖注入），还承载 SDK 状态（`usage`、`_approvals`、`_tool_invocations`、`turn_input`、`tool_input`）；混淆会导致模型看不见业务数据、`RunState` 序列化泄漏敏感密钥或 `as_tool` 共享可变状态冲突。
  2. `input_guardrails` 只在首节点 `Agent A` 运行（`run_in_parallel=True` 并发启动可能已产生成本，`False` 阻塞在模型前）；`output_guardrails` 只在最终输出 `Agent C` 运行；与 `conversation_id`/`previous_response_id` 混用抛 `UserError`，因被拦截的响应已写入服务端历史无法本地撤回。
- **1分标准**：知道 `context` 不发模型与首尾护栏规则，但漏掉 SDK 元数据/序列化风险或服务端会话互斥根本原因。
- **0分红线**：认为 `context` 拼进 system prompt、每次 Handoff 跑目标 `input_guardrails`、或每轮工具输出都跑 `output_guardrails`。

### Q5 评分标准（设计取舍：Responses API Item 作为内部规范线协议）
- **2分要点**：
  1. Why B：无损承载异构 Item（reasoning、托管工具、MCP、computer/shell/apply_patch、compaction 等）与服务端会话能力，推荐路径 `OpenAIResponsesModel` 零转换直通。
  2. B 的代价（≥3 点）：千行级双向 `chatcmpl_converter` + `ChatCmplStreamHandler`；伪造 ID 补丁 `FAKE_RESPONSES_ID` 泄漏到核心追踪器；Responses 特性在 Chat Completions 降级/告警/`strict_feature_validation` 报错；第三方自定义 `Model` 需构造 OpenAI Pydantic `ResponseOutputItem`/`ResponseCompletedEvent`。
- **1分标准**：懂 Responses 能力更丰富且需转换，但漏掉具体泄漏抽象与工程代价。
- **0分红线**：认为内部用 Chat Completions 或供应商无关自定义类，或说不出任何代价。

### Q6 评分标准（设计取舍：Handoff vs `Agent.as_tool()`）
- **2分要点**：
  1. Why B：`as_tool()` 经理保持控制权、子 Agent 嵌套跑完返摘要再多一轮转述；Handoff 通过 `NextStepHandoff` 直接替换外层 `current_agent` 接管对话与历史、少一轮转述无损路由。
  2. Handoff 局限（≥3 点）：单轮多 Handoff 只执行第一个、其余注入忽略输出；`input_filter`/`nest_handoff_history` 在服务端托管会话下不可用且 `nest_handoff_history` 非安全脱敏；Handoff 不触发目标 `input_guardrails` 且本地 Shell/ApplyPatch 的 `always_approve` sticky 审批跨 Agent 共享。
- **1分标准**：能区分控制权移交 vs 工具委派，但缺源码级局限细节。
- **0分红线**：认为两者只是语法糖、认为 Handoff 支持单轮多路并行回复、或认为 `nest_handoff_history` 自动脱敏。

### Q7 评分标准（指挥 Code Agent：接入自定义非 OpenAI LLM Provider）
- **2分要点**：
  1. 实现 `Model`（`get_response` / `stream_response` + 可选 `get_retry_advice`/`close`）与 `ModelProvider`（`get_model`/`aclose`），通过 `MultiProviderMap.add_provider("corp", ...)` + `MultiProvider` 注入 `RunConfig(model_provider=...)`，严禁改 `Runner`。
  2. 核心不变量（≥4 条）：接受 `TResponseInputItem`/`tools`/`handoffs`（转成工具）/`output_schema` 并返回 `ModelResponse`；流式必须以携带完整 `Response` 的 `ResponseCompletedEvent` 结束；`call_id` 非空唯一且整个 run/`RunState` 恢复谱系绝不可复用（否则 `ModelBehaviorError`）；遵守 `ModelTracing` 脱敏开关与 provider 所有权关闭语义。
- **1分标准**：知道实现 `Model`/`ModelProvider` + `MultiProvider`，但漏掉 `call_id` 唯一契约、`ResponseCompletedEvent` 或 `ModelTracing` 等关键不变量。
- **0分红线**：改 `Runner` 硬编码分支、返回原始 dict、或忽略 `handoffs` 暴露为工具。

### Q8 评分标准（指挥 Code Agent：实现自定义分布式 Session 存储）
- **2分要点**：
  1. 实现 `Session` Protocol（`session_id`、`session_settings` + `get_items`/`add_items`/`pop_item`/`clear_session`）；如需 `RunContextWrapper` 须给**全部 4 个方法**同时增加 `wrapper` 关键字参数（`_session_accepts_wrapper`）；历史合并策略走 `RunConfig.session_input_callback`。
  2. 核心不变量（≥4 条）：`get_items(limit=N)` 返回**最近 N 条且按时间正序（旧→新）**；`pop_item()` 严格 LIFO 用于 `rewind_session_items` 失败回滚；完整保真 `TResponseInputItem` 及 `function_call`/`output` 配对；与 `conversation_id`/`previous_response_id` 互斥，且落盘时机由 Runner 掌控（配合 `OutputGuardrail`/HITL 暂存 `_pending_session_write` 与取消边界）。
- **1分标准**：知道 4 方法与正序/互斥，但漏掉 `pop_item` 回滚用途、4 方法全量 `wrapper` 规则或落盘时机契约。
- **0分红线**：改 `Runner`/`session_persistence.py`、把 `limit` 做成倒序/最早 N 条、留空 `pop_item`，或允许与服务端会话混用。
