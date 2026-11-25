# 跨模型 & 跨 Harness 对照实验报告（HY4 vs GPT-6.2 Sol）

> 实验日期：2026-11-25
> 控制变量：同一份 `explain` v5 skill、同一份仓库语义地图、同一句极简提示词、同一套双盲 8 题架构理解基准卷（[scrapy_quiz.md](./scrapy_quiz.md) / [openai_agents_quiz.md](./openai_agents_quiz.md)）。

## 1. 全量成绩与质量对照表

| 组合（Harness + 模型 + Skill） | 基准仓 | 耗时 / 规模 | Chrome 审计 | P1 白板流 | P2 骨架边界 | P3 Why B not A | P4 指挥 Agent | **总分 (/16)** | 定性观察（可读性 / 原创度 / 架构准确度） |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| DSH + HY4 (v3 基线) | `scrapy` | 6卡 / 52帧 | — | 2/4 | 0/4 | 0/4 | 2/4 | **4 / 16** | 套模板、叠字、稻草人对比 |
| DSH + HY4 (v5) | `scrapy` | 6卡 / 52帧 / 45KB | **0 问题** | 2/4 | 3/4 | 2/4 | 3/4 | **10 / 16** | ⚠️ 直接照抄 `builder.md` 的餐馆/银行类比，每张卡套同一套 9 步标题模板 |
| Codex + HY4 (v5) | `scrapy` | **28 min** / 6卡 / 47帧 / 46KB | **0 问题** | 1/4 | 2/4 | 0/4 | 3/4 | **6 / 16** | ⚠️ 换 Codex 仍照抄 `builder.md` 类比，且反复卡在几何报错磨了 28 分钟 |
| **Codex + GPT-6.2 Sol (v5)** | `scrapy` | **9 min** / 5卡 / 39帧 / 27KB | **0 问题** | 1/4 | 2/4 | 2/4 | 2/4 | **7 / 16** | ✅ **零照抄、全原创类比、教科书级表达**；仅因过度克制（4 张决策卡、每帧 68 字）漏掉双向洋葱序与 `DiskDupeFilter` |
| DSH + HY4 (v3 基线) | `openai-agents` | 6卡 / 51帧 | — | 2/4 | 0/4 | 1/4 | 2/4 | **5 / 16** | 错划骨架、完全漏掉 `Agent.as_tool()` |
| DSH + HY4 (v5) | `openai-agents` | 6卡 / 52帧 / 61KB | **0 问题** | 2/4 | 1/4 | 1/4 | 2/4 | **6 / 16** | ⚠️ 零示范重叠时原形毕露：仍把 `Session`/`RunState` 错塞进骨架、自相矛盾、仍完全漏掉 `Agent.as_tool()` |
| **Codex + GPT-6.2 Sol (v5)** | `openai-agents` | **9 min** / **4卡 / 33帧 / 23KB** | **0 问题** | 1/4 | 1/4 | 1/4 | 0/4 | **3 / 16** | ✅ **唯一正确划清 100 行真骨架、唯一独立挖出 `Agent.as_tool()` vs `Handoff` + 单轮多 Handoff + `reset_tool_choice` 死循环**；盲测失分全部源于严格只做了 3 张第一圈核心卡，把第二圈（Session/HITL/Provider/Guardrails）跳过了 |

> 注：同时尝试了 `tcodex/deepseek-v4-pro-ioa`（与 `hy4` 共用 ioa 后端触发 429 限流）与 `server/wyy22/claude-opus-5-5`（远程钱包余额 `$0.235` 不足提前中止）。

---

## 2. 三个核心实验结论

### 结论 A：HY4 确实存在明确的模型能力天花板（换 Codex harness 救不了）
1. **效率差 3 倍**：同样用 `codex`，`GPT-6.2 Sol` 9 分钟一次跑通，`HY4` 在 `scrapy` 磨了 28 分钟且反复触发几何冲突。
2. **严重过拟合/照抄示范**：`HY4` 在 DSH 和 Codex 下都原封不动照抄了 `builder.md` 里的「餐馆 16 口锅 / 5MB 出菜台 / 5 秒闹钟 / 银行窗口免检章」，并在每个卡片上机械复读 `1. 承接上站 → 2. 备选 A → 3. 方案 B → 6. 非顺风 → 9. 代价边界`；一旦遇到无示范重叠的 `openai-agents-python`，立刻打回原形（6/16，仍划错核心骨架、仍漏 `Agent.as_tool()`）。
3. **真实架构洞察差距巨大**：`GPT-6.2 Sol` 零照抄，全部原创贴切类比（「档案室抄录员」「维修店推单 vs 拉单 + 定时柜」「总机咨询 vs 转电话」），并从源码独立挖出航空客服换座主线、`Agent.as_tool()` vs `Handoff`、单轮多 Handoff 忽略机制与 `reset_tool_choice` 死循环——在它覆盖的每一张卡上，可读性与架构准确度都碾压 HY4。

### 结论 B：为什么 GPT-6.2 Sol 读起来远胜 HY4，盲测总分却只有 7/16 和 3/16？
这反过来暴露了我们 **v5 skill 自身的 3 个设计瑕疵**（改完后 GPT-6.2 Sol 分数会直接起飞）：
1. **选卡范围写得过窄（导致 GPT-6.2 只做 3 张卡）**：`SKILL.md` 写“3–5 张卡，第二圈扩展默认不进主线”，守规矩的强模型（GPT-6.2）把 `openai-agents` 的 `Session`、`RunState` 审批、`ModelProvider` 适配器、护栏严格划进第二圈后就**真的不给它们写卡了**，直接放弃了盲测卷里 5 道题（10/16 分）的考察面！
   - **修法**：明确要求 **5 张 `dec-*` 卡** = **2–3 张第一圈核心闭环卡** + **2–3 张第二圈核心扩展契约卡**（如中间件/适配器契约 + 持久化/恢复契约）。
2. **`reading.mjs --stats` 旧指标误导强模型过度压缩字数**：`reading.mjs` 仍保留旧时代的 `framesOver60Chars` 统计，GPT-6.2 运行 `reading.mjs --stats` 后刻意把每帧压缩到 **58–75 字**，为了凑短把双向洋葱序、`DiskDupeFilter`、`ResponseCompletedEvent` 等硬核细节裁掉了。
   - **修法**：把 `reading.mjs` 的统计阈值更新为匹配两拍法的 `framesOver320Chars`，并提示模型每帧用足 140–260 字讲透「例子 + 专业机制 + 关键细节」。
3. **`builder.md` 示范文本本身带了 Scrapy 的 16/5MB/5s 数字**：导致 HY4 在 `scrapy` 上“伪高分”（照抄示范）。
   - **修法**：将 `builder.md` 的示范彻底替换为中性的“工单/发稿”领域数字，消除任何基准仓泄漏。
