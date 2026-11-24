---
name: explain
description: 以“项目主创 / Tech Lead 视角”把陌生代码仓库讲成可放映的设计动画：1 张系统设计蓝图（Blueprint）+ 4–8 张核心设计决策卡（Decision Card，每张 5–8 帧声明式场景动画）+ 1 条架构漫游（Architecture Tour），明确折叠 80% 工程杂活。Use when the user asks to generate codemap and explainer animations (“生成 codemap 和讲解动画”, “做成讲解”, “沉淀设计”), asks how a repo is designed, or wants to deeply own an unfamiliar codebase.
---

# explain：设计优先（Design-First）的仓库讲解动画

## 目标体验（北极星）

读完产出的地图和卡片后，一个新手拿到陌生仓库应该产生这种感觉：
> **“这个项目像是我想清楚了架构与取舍，指挥 Code Agent 帮我写完工程杂活做出来的”**——而不是“我逐行背诵了 1600 帧代码执行细节”。

因此，本技能只讲 **Why（问题约束、方案权衡、核心机制、代价边界）**，**绝不**把代码做成逐行单步调试器。

## 三级认知金字塔（严格遵守）

| 层级 | 卡片 `kind` | 数量 | 帧数 | 讲什么 |
|---|---|---|---|---|
| **Tier 0 系统蓝图** | `blueprint` | **全仓 1 张** | 4–6 帧 | 30 秒主创简介、核心约束、顶层架构分块、数据形态主线、**显式列出可忽略的工程杂活区**、面试官高频追问 |
| **Tier 1 核心设计决策** | `decision` | **全仓 4–8 张** | **5–8 帧/张** | 只选“有非显而易见 Trade-off / 核心数据或算法变换 / 关键瓶颈解法”的设计点；每张卡走完「痛点撞墙 → 方案对比 → 真实样例机制 → 代价与代码锚点」 |
| **Tier 2 实现下钻** | `drilldown` | **默认 0 张** | 4–8 帧 | **绝不预生成！** 仅当用户追问某个具体函数的实现细节或排障时按需生成 |

## 硬规则（防膨胀、便宜模型友好）

1. **杂活过滤器（Plumbing Filter）**：CLI 参数解析、启动/分发脚本、日志/配置加载、常规 CRUD、框架装配/重试/并发样板，**一律不做动画卡**，只在蓝图卡的 `<ex-plumbing>` 中点名折叠。
2. **严禁按函数逐个发卡**：一条路线只停在 **4–8 个架构阶段或关键决策点**（使用 `mode: "architecture"`，支持 `region:<id>` 作为步骤），绝不拆出十几二十步、几十张卡。
3. **一律用声明式 `<ex-scene>` 自动布局，禁止手写裸 SVG 坐标**：
   - 在 `media/scenes/<name>.yaml` 里写 `layout: flow | compare | layers | grid` + 节点与步骤，由 `codeatlas card bake` 自动算坐标，**天然 0 重叠、天然暗色适配、天然支持全屏「放映」与语音朗读**。
   - **禁止**手写几十 KB 的 `<svg>` + CSS radio stepper，也**禁止**跑 `qa.mjs` 去修手写像素坐标。
4. **严格控帧**：每张卡 **5–8 帧**（蓝图 4–6 帧）。超过 8 帧说明掉进了代码实现细节，必须删减合并。
5. **每张卡必须带全局 GPS（`context`）**：在 `card.yaml` 填好 `kind` 和 `context: {role, problem, tradeoff}`，让读者在放映时永远知道“我在全局哪一块、解决什么痛点”。
6. **高性价比执行（总代理数 ≤ 10）**：
   - 蓝图与决策卡可由主代理直接写，或按“1 张卡 = 1 个轻量写卡子代理”并行写（最多 4–8 个，绝不嵌套子代理）。
   - 写完所有卡后，只做 **1 轮**「面试官 / Tech Lead 审查」（[references/reviewer.md](references/reviewer.md)），最多修订 1 次即收口。

## 标准工作流

### 场景 A：用户要求整体生成（如“帮我生成 codemap 和讲解动画”）→ 直接执行到底，无需中途反复追问

1. **确保地图语义层就绪**：检查是否已有 `.codemap/regions.yaml`；若没有或还是草稿，先按 `codeatlas` 技能执行 `scan` → `regionize` → 补齐顶层 `relations` 与核心区域 `notes`。
2. **架构师盘点（Design Audit）**（详见 [references/routes.md](references/routes.md)）：
   - 读 README、`codeatlas outline`、关键区域 `context` 和核心文件代码（`show --code`）。
   - 提炼出：
     - **1 张系统蓝图**（`id: repo-blueprint`，`kind: blueprint`）
     - **4–8 个核心设计决策点**（每个必须能说清“朴素方案为什么不行 → 本项目怎么破局 → 付出了什么代价”）
     - **1 份工程杂活黑盒清单**（明确告诉读者哪些目录/模块不用细看）
3. **生成并烘焙卡片**（写法见 [references/builder.md](references/builder.md)）：
   - 在临时草稿目录（仓库外，如系统临时目录或 `.codemap/cache/drafts/`）为每张卡写入：
     - `card.yaml`（含 `kind`、`context`、`anchors`）
     - `media/scenes/<scene>.yaml`（使用 `layout: flow|compare|layers|grid`，5–8 步）
     - `index.html`（含 `<ex-brief>` + `<ex-scene>` + `<ex-tradeoff>` + 关键代码 `atlas://` 链接）
   - 逐张执行：
     ```bash
     codeatlas card bake <draft-dir>
     codeatlas card validate <draft-dir> -r <repo>
     codeatlas card apply <draft-dir> -r <repo>
     ```
4. **创建 1 条架构决策漫游（Architecture Tour）**：
   - 建 `mode: "architecture"` 的 tour（4–8 步），每一步对应一个核心架构阶段或决策点（`at` 可用 `region:<id>` 或关键文件/符号），挂上对应的 `card: <id>`，执行 `validate` → `apply`。
5. **1 轮面试官审查**：
   - 按 [references/reviewer.md](references/reviewer.md) 对全套卡片做一次总审（可开 1 个独立上下文子代理，或按清单严格自检）：检查有没有混入工程杂活、是否只讲 How 没讲 Why、是否能在 3 分钟内口述项目全貌与 3 个核心取舍。仅修阻塞项，最多 1 轮。
6. **构建与交付**：
   - 执行 `codeatlas build -r <repo>`。
   - 汇报：① 30 秒主创简介；② 蓝图卡 + 4–8 张决策卡清单（每张一句话点出“痛点 → 取舍”）；③ 已折叠的杂活区；④ `codeatlas serve -r <repo>` 查看方式。

### 场景 B：用户追问某一个具体问题 / 局部实现

1. 先用人话直接回答（先结论与为什么，再机制）。
2. 若属于核心设计决策且尚无对应卡，建议新建/更新 1 张 `decision` 卡；若属于局部排障细节，按需生成 1 张 `drilldown` 卡（4–8 帧），同样用 `<ex-scene>` 自动布局。

## 参考文档

- [references/routes.md](references/routes.md)：架构师盘点（怎么筛设计决策、过滤杂活）与 `mode: "architecture"` 漫游建法。
- [references/builder.md](references/builder.md)：声明式 `<ex-scene>` 决策卡与蓝图卡的完整写法与样例。
- [references/reviewer.md](references/reviewer.md)：面试官 / Tech Lead 视角总审清单（1 轮收口）。
