---
name: explain
description: 两阶段“先答辩稿、再动画”的架构理解引擎：阶段 1 先产出 1 页带「有据/推演」标记与真实方案对比的设计答辩稿并内部自审；阶段 2 照审定蓝图生成 1 张全景总控台 + 3–5 张放大镜演进卡（前置自检追问、非顺风分支与失效演练、公开扩展口与 Agent 硬契约），全部经 `codeatlas card validate`（含静态纯净度、阈值核对与真实 Chrome 几何审计）自动闭环后落库。Use when the user asks to generate codemap and explainer animations (“生成 codemap 和讲解动画”, “做成讲解”, “沉淀设计”), asks how a repo is designed, or wants to deeply own an unfamiliar codebase.
---

# explain：两阶段架构答辩稿 + 活体动画引擎

> **分工原则**：帧数、连线、边标签长度、口播禁私有名/代码表达式、数字阈值核对、真实浏览器防叠字/防压框/防穿线全部由 **`codeatlas card validate`** 自动把关；报错就按提示改到 `"ok": true`。你的脑力全部集中在真正决定架构理解深度的 **4 项判断力**上。

## 目标产物（严格控制体量，拒绝摊大饼）

| 产物 | 数量 | 职责 |
|---|---|---|
| **阶段 1：1 页设计答辩稿** | 1 份（存 `.codemap/design-brief.md`） | 先审理解对不对：原生主角故事 + 100 行真骨架边界 + 3–5 组「真实备选 A vs 实际方案 B（含代价与有据/推演标注）」+ 术语表 |
| **第 0 站：`repo-blueprint`** (`blueprint`) | **1 张**（6–8 帧） | 全景总控台：用原生主角一镜到底跑完真骨架接力，并清晰剥离可插拔扩展与杂活黑盒 |
| **第 1–5 站：`dec-01..0N`** (`decision`) | **3–5 张**（8–10 帧/张） | 放大镜演进卡：顶部 `<ex-map>` 坐标 + **揭晓前自检追问** + 活体动画（含非顺风分支/删掉即崩溃演练）+ `<ex-tradeoff>` 真实取舍（标「有据/推演」）+ 术语表 + 公开扩展口与 Agent 红线 |
| **架构漫游** (`mode: "architecture"`) | **1 条** | 串起 `repo-blueprint` → `dec-01..0N`（`drilldown` 默认 0 张，仅用户追问时按需生成） |

## 四项核心判断力（决定理解深度，机器替不了你）

1. **真实备选方案对比（严禁卡通稻草人！）**：
   - 不要拿“只有裸字符串/写死一个 `requests.get()`”这种没人会写的稻草人充数；每张 `dec-*` 卡必须对比**工程师真会考虑的备选方案 A** vs **仓库实际选的方案 B**，并写出方案 B 的 **≥2 个真实工程代价/不兼容项/泄漏抽象**。
   - 每条设计理由必须诚实标注来源：**`[有据：文档/注释/commit 出处]`** 或 **`[推演：从代码约束反推]`**，绝不把猜测伪装成原作者意图。
2. **真·100 行承重骨架 + 删掉即崩溃演练**：
   - 切分第一圈（核心骨架）前做删减测试：“删掉它，最小可运行核心还能不能成立？”中间件、去重、管线、持久化、可观测等可插拔层放第二圈，别混进核心；核心编排原语（如主循环、路由/交接控制权）则必须留在第一圈。
   - 遇到保护性机制（合批调度、心跳、在途计数、重置工具选择、孤立调用清理等），**不要只报名字，必须演清「删掉它在什么真实场景会死循环 / 永久卡死 / 丢数据」**。
3. **不只演顺风路（Happy Path）**：
   - 每张 `dec-*` 卡用 2–3 帧演透真实异常/短路折返/中断恢复/双轨分流分支，且生命周期时机必须通过 `codeatlas show --code` 核实，绝不凭印象写错触发点。
4. **公开扩展口 + Coding Agent 致命红线**：
   - `<ex-brief>` 优先指向官方公开配置项、Protocol 或扩展接口（不要教人去改内部 helper 文件），并写出 **≥2 条写错必炸的硬契约**（如调用时机先后、重入死锁、终止事件、ID 不可复用、排序语义、序列化限制）。

## 两阶段全自动执行流程（一条提示词跑到底）

1. **确保地图语义层就绪**：若尚无 `.codemap/regions.yaml`，先按 `codeatlas` 技能完成 `scan` → `regionize` → 顶层 `relations` 与核心区域 `notes`。
2. **阶段 1 — 写 1 页设计答辩稿并内部审过**（见 [references/routes.md](references/routes.md) 与 [references/reviewer.md](references/reviewer.md) §1）：
   - 读源码（`README`/`examples`/`docs` + 核心文件 `show --code`），写出 `.codemap/design-brief.md`；
   - 立刻按 [references/reviewer.md](references/reviewer.md) §1 核查（重点拦截稻草人对比、骨架划错圈、漏掉真实代价或无据臆测），修定后再进入阶段 2。
3. **阶段 2 — 批量制卡 + `validate` 自动闭环**（见 [references/builder.md](references/builder.md)）：
   - 照审定答辩稿依次生成 `repo-blueprint` 与 `dec-01..dec-0N`；
   - 每张卡执行：`codeatlas card bake <dir>` → `codeatlas card validate <dir> -r <repo>`（自动跑静态纯净度、数字阈值与 Chrome 几何审计）→ **按报错修复直到 `"ok": true`** → `codeatlas card apply <dir> -r <repo>`。
4. **建 1 条架构漫游 + 终审收口**：
   - 写入 `mode: "architecture"` 漫游；用 `scripts/reading.mjs` 抽检文字稿，按 [references/reviewer.md](references/reviewer.md) §2 做 1 轮终审（最多修 1 轮）；
   - 执行 `codeatlas build -r <repo>` 并向用户汇报答辩稿路径与卡片清单。

## 参考文档

- [references/routes.md](references/routes.md)：阶段 1「1 页设计答辩稿」模板、真骨架切分法、架构漫游 JSON。
- [references/builder.md](references/builder.md)：导师口吻示范、引擎原子原语、前置追问与 `<ex-tradeoff>` / `<ex-brief>` 页面范例。
- [references/reviewer.md](references/reviewer.md)：阶段 1 答辩稿门禁 + 阶段 2 终审门禁。
