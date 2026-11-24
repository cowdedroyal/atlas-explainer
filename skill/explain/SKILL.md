---
name: explain
description: 用“1 条贯穿全仓的真实业务故事 + 从 0 到 1 因果演进的活体数据动画”把陌生仓库讲透：1 张极简骨架蓝图（Blueprint）+ 3–5 张因果演进决策卡（使用 record/list 演出真实数据结构变化与朴素方案崩溃），拒绝 AI 架构八股文与术语轰炸。Use when the user asks to generate codemap and explainer animations (“生成 codemap 和讲解动画”, “做成讲解”, “沉淀设计”), asks how a repo is designed, or wants to deeply own an unfamiliar codebase.
---

# explain：故事驱动、从 0 到 1 演活仓库设计

## 北极星体验（验收的唯一标准）

读者看完这套地图和动画后，应该做到 **4 件事**：
1. 能在白板上画出一个具体用户请求从头到尾经过的**核心数据结构变化**；
2. 知道“如果让我从零造一个 **100 行最小可用版**”，哪 **3–4 个核心机制**是骨架，其余都只是外围扩展或工程杂活；
3. 面试官追问“为什么选 B 不选 A / 如果需求变成 X 会怎么改”时，有底气现场推演；
4. 能直接给 Code Agent 下精准架构级指令（知道动哪块、不能破坏什么契约）。

> **彻底告别两类失败**：
> - ❌ **逐行代码汇编**（48 张卡 × 35 帧手写 SVG，讲空值 guard 和语法细节，看完忘全局）；
> - ❌ **AI 架构八股文**（堆砌“三层解耦/判别联合/南向适配/横切契约”等黑话，图里只有几个抽象名词盒子+小标签乱跳，看完脑子是空的）。

## 黄金架构：1 个主角故事 + 1 张骨架蓝图 + 3–5 张因果演进卡

| 层级 | 卡片 `id` & `kind` | 数量 | 帧数 | 核心任务 |
|---|---|---|---|---|
| **第 0 站：极简骨架蓝图** | `repo-blueprint` (`blueprint`) | **1 张** | 4–6 帧 | 定下**全仓唯一主角故事**；把全仓清晰划成三圈：**① 100 行核心骨架（3–5 块）**、**② 外围扩展插件（先不进主线！）**、**③ 工程杂活黑盒（直接忽略）** |
| **第 1–5 站：0→1 因果演进决策卡** | `dec-01` .. `dec-05` (`decision`) | **严格 3–5 张** | **5–7 帧/张** | **按因果顺序接力讲同一个主角故事**：上一站跑通了什么 → 故事里来了什么新需求 → 朴素改法当场怎么炸（用活体数据演出来！）→ 本项目改了什么数据结构化解 → 指挥 Agent 改这里的契约与入口 |
| **按需下钻** | `drilldown` | **默认 0 张** | 4–7 帧 | 绝不预生成！外围大子系统（如语音/沙箱/某冷门插件）或局部函数，仅在用户专门追问时再按需生成 |

## 六条硬门禁（违反任何一条即打回）

1. **必须有一条贯穿全仓的真实业务故事（Golden Story）**：
   - 动笔前先为这个仓库选定 **1 个具体、有真实字段值的业务场景**（例如 Agent 框架用 *“用户发消息：帮我退掉订单 #1024”*；Web 框架用 *“收到 `POST /orders` 创建订单”*）。
   - `repo-blueprint` 和所有 `dec-01..dec-05` **必须全部用这同一个故事接力演完**！严禁每张卡各讲各的抽象概念。
2. **严控 3–5 张核心骨架卡，外围子系统不许挤进主线**：
   - 不要把全仓每个大目录都做一张卡（不要做到 8–10 张平铺词典！）。只做 **100 行最小版绝对删不掉的 3–5 个核心机制**；外围扩展模块只在蓝图卡里一句话标注挂在哪个扩展口上。
3. **画面必须用活体数据组件（`record` / `list`）真演数据变化，禁止空盒子+跳标签**：
   - 每张 `dec-*` 卡的 `<ex-scene>` **必须至少包含 1 个 `kind: record`（活体键值/JSON 卡片）或 `kind: list`（活体列表/队列/调用栈）**，并用 `patch` / `append` / `pop` 演出真实数据一行行变化！
   - 优先使用 **`layout: split`**（左列 `side: left` 演朴素方案栈/状态怎么分裂崩溃，右列 `side: right` 演本项目怎么原地修改/追加），画布方正大字，**永不拉成超宽扁长条**。
   - **禁止**全图只有几个抽象名词 `box` + 一个 `chip` 在头顶瞬移！
4. **严禁八股黑话与术语轰炸**：
   - 禁止使用“南向适配层、判别联合、唯一线格式、横切契约、双视图对账、序列化兼容面”这类咨询味黑话；一律用大白话讲透（如“同一张事件清单”、“把运行现场存成 JSON 文件”）。
   - **每帧最多引入 1 个真实代码名**（且必须先用大白话+例子讲完作用，再括号附代码名）；一句话连甩 3 个未解释标识符 = 直接不合格。
5. **开屏直奔动画，零车轱辘重复**：
   - 卡片 `index.html` 顶部只写 **1 句承上启下的故事引入**，紧接着就是 `<ex-scene>` 舞台，**不要**在动画前面再放 `<ex-brief>` 重复总结痛点/方案/代价！
   - 动画下方只放 1 块极简 **「给 Code Agent 下指令指南」**（不能破的 1–2 条契约 + 改需求动哪 1–2 个代码入口）。
6. **高性价比收口**：
   - `codeatlas card bake` → `codeatlas card validate` → `codeatlas card apply` 一次过；全套完成后只做 **1 轮**「主创白板自检」（[references/reviewer.md](references/reviewer.md)），最多修订 1 轮。

## 标准工作流

当用户说“按 `codeatlas` 和 `explain` skill 生成 codemap 和讲解动画”时，**直接执行到底**：

1. **确保语义地图就绪**：若尚无 `.codemap/regions.yaml`，先按 `codeatlas` 技能完成 `scan` → `regionize` → 顶层 `relations` 与核心区域 `notes`。
2. **骨架盘点与定主角故事**（见 [references/routes.md](references/routes.md)）：
   - 读 README、`codeatlas outline` 与核心源码（`show --code`）。
   - 定下：**① 1 个贯穿全仓的业务故事**；**② 100 行最小版的 3–5 个因果演进机制（按 v0 → v1 → v2 → v3 排序）**；**③ 外围扩展与工程杂活清单**。
3. **写卡、烘焙、校验、落库**（见 [references/builder.md](references/builder.md)）：
   - 在仓库外临时目录生成 `repo-blueprint` + `dec-01` .. `dec-0N`（N = 3..5）。
   - 逐张执行 `codeatlas card bake` → `codeatlas card validate -r <repo>` → `codeatlas card apply -r <repo>`。
4. **建 1 条因果演进架构漫游**：
   - `mode: "architecture"`，步骤严格对应 `repo-blueprint` → `dec-01` → … → `dec-0N`，挂好 `card` 后 `validate` → `apply`。
5. **1 轮主创白板审查**（[references/reviewer.md](references/reviewer.md)）：重点拦截八股黑话、空盒子动画、术语轰炸和主线混入外围模块。
6. **`codeatlas build -r <repo>` 并汇报**：给出主角故事线、100 行骨架清单、已折叠的外围扩展与杂活区，以及 `codeatlas serve` 地址。

## 参考文档

- [references/routes.md](references/routes.md)：如何定主角故事、区分“核心骨架 vs 外围扩展 vs 工程杂活”并建因果漫游。
- [references/builder.md](references/builder.md)：`record` / `list` + `layout: split` 活体数据动画的完整 YAML/HTML 写法与范例。
- [references/reviewer.md](references/reviewer.md)：1 轮白板反八股审查清单。
