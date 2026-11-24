---
name: explain
description: 以“资深导师白板聊天风 + 声明式活体渲染引擎”把陌生仓库讲透：1 张全景总控台蓝图（一镜到底演完主线）+ 3–5 张 8–10 帧深度演进卡（带本站坐标 ex-map、动态状态印章、智能弯折聚焦连线、大白话↔专业术语对照表、主创自检追问与 Agent 修改指南），做到粗中有细、细中有粗，既听得懂又会专业表达。Use when the user asks to generate codemap and explainer animations (“生成 codemap 和讲解动画”, “做成讲解”, “沉淀设计”), asks how a repo is designed, or wants to deeply own an unfamiliar codebase.
---

# explain：资深导师白板课 + 声明式活体动画引擎

## 北极星体验（粗中有细、细中有粗、有人味）

读者看完这套地图和动画后，应该有这种感觉：
> **“像是一位靠谱的架构师前辈在白板前跟我边画边聊了 15 分钟——我既看懂了核心骨架和关键局部规则，又学会了怎么用专业术语跟面试官讲清取舍，还能直接指挥 Code Agent 精准改这个仓库。”**

## 核心架构：1 张全景总控台 + 3–5 张放大镜演进卡

| 层级 | 卡片 `id` & `kind` | 数量 | 帧数 | 粗细分工 |
|---|---|---|---|---|
| **第 0 站：全景总控台** | `repo-blueprint` (`blueprint`) | **1 张** | **6–8 帧** | **粗中有细**：用目标仓库原生主角请求，**一镜到底演完请求穿过全部 3–5 块骨架的数据接力**，同时圈出外围扩展与工程杂活黑盒 |
| **第 1–5 站：放大镜演进卡** | `dec-01` .. `dec-05` (`decision`) | **严格 3–5 张** | **8–10 帧/张** | **细中有粗**：顶部挂 `<ex-map>` 全局坐标条；前 2 帧承接上站快照+演撞墙，中间 5–6 帧深演局部关键规则与字段流转，最后 1–2 帧收口代价并预告下一堵墙；底部附**专业表达对照表 + 主创自检小追问 + Agent 改动指南** |
| **按需下钻** | `drilldown` | **默认 0 张** | 5–8 帧 | 绝不预生成！外围插件或冷门函数仅在用户追问时按需生成 |

## 八条硬门禁

1. **原生故事挖掘（严禁照搬外来案例）**：必须从目标仓库自己的 `README.md`、`examples/`、`tests/` 挖出 1 个真实业务任务作为全仓唯一主角故事。
2. **资深导师白板聊天风（严禁念代码表达式！）**：
   - 每帧 `detail` 像前辈在白板前聊天：多用启发式设问（*“你想想，如果这时同时飞出 500 个请求会怎样？”*）+ 工程直觉 + 自然嵌入专业术语（*“这在架构里叫背压（Backpressure）”*）；
   - **旁白只讲关键阈值、核心规则和字段怎么变**（如“16 并发上限、5 MB 内存阈值、指纹排除哪些字段”），**严禁把代码表达式、链式属性或下划线私有方法名念进旁白**（如 `not running or not _slot`、`_start_scheduled_requests()` 绝对禁止进 `detail`！它们安静放在卡片 `sub`、底部对照表与 `atlas://` 代码锚点里）。
3. **全景总控台 + `<ex-map>` 本站坐标（细中有粗不迷路）**：
   - `repo-blueprint` 必须一镜到底演完主角请求穿过全部骨架块；
   - 每张 `dec-*` 卡顶部必须放 `<ex-map>` 标出“全部骨架块中，我当前在哪一块、上下游是谁”。
4. **8–10 帧拉长正片 + 严格状态接力**：
   - `dec-0(k+1)` 第 1 帧原样承接 `dec-0k` 结束时的真实状态与编号（绝不重置从 `[0]` 重来）；
   - 压缩铺垫（前 2 帧），用 5–6 帧把内部机制真正演透。
5. **用足渲染引擎的原子原语（零混乱）**：
   - 必用 `record` / `list` 演活真实数据变化；
   - 在撞墙、放行、暂停、落盘等关键帧贴上动态状态印章 **`badge`**（如 `✗ 撞墙`、`✓ 放行`、`⏸ 背压暂停`）；
   - 每张场景画带短标签（**≤ 12 汉字**）的 `edges` 箭头，并在多边场景中用 `active_edges` 或 `focus` 只点亮当前动作的 1–2 条边（引擎会自动双向弯折、置顶胶囊底色、淡化无关连线、自动折行防文字撞车）；
   - 3–5 张卡至少混用 2–3 种布局（`split` / `flow` / `layers` / `grid`）。
6. **大白话 ↔ 专业表达双轨对照**：动画讲大白话（关键帧标题可括号标术语），动画下方必附 **「专业表达对照表（大白话 | 专业架构术语 | 面试怎么一句讲清）」**。
7. **每张卡末尾必附「主创自检小追问（`<details class="ex-quiz">`）」+「指挥 Agent 改这里（`<ex-brief>`）」**：给读者一道真实的改造/面试追问（点击看思路），再给出不能破的契约与真实代码锚点。
8. **1 轮总审收口**：全套卡 `bake` → `validate` → `apply` 后，按 [references/reviewer.md](references/reviewer.md) 做 1 轮总审（最多修 1 轮），然后 `codeatlas build`。

## 标准工作流

当用户说“按 `codeatlas` 和 `explain` skill 生成 codemap 和讲解动画”时，**直接执行到底**：

1. **确保地图语义层就绪**：若尚无 `.codemap/regions.yaml`，先按 `codeatlas` 技能完成 `scan` → `regionize` → 顶层 `relations` 与核心区域 `notes`。
2. **原生故事挖掘 + 三圈切分 + 接力规划**（见 [references/routes.md](references/routes.md)）。
3. **写卡、烘焙、校验、落库**（见 [references/builder.md](references/builder.md)）：依次产出 `repo-blueprint` + `dec-01` .. `dec-0N`（N = 3..5），每张执行 `codeatlas card bake` → `codeatlas card validate -r <repo>` → `codeatlas card apply -r <repo>`。
4. **建 1 条因果演进架构漫游**（`mode: "architecture"`，对应蓝图 → `dec-01..0N`）。
5. **1 轮导师口吻与深度总审**（[references/reviewer.md](references/reviewer.md)），修完阻塞项后 `codeatlas build -r <repo>` 并汇报。

## 参考文档

- [references/routes.md](references/routes.md)：原生故事挖掘、三圈切分、全景总控台与状态接力规划。
- [references/builder.md](references/builder.md)：导师白板口吻写法、引擎原子原语（`record`/`list`/`badge`/`active_edges`）、`<ex-map>` 与 `<details class="ex-quiz">` 完整范例。
- [references/reviewer.md](references/reviewer.md)：1 轮总审门禁（重点拦截“机器念代码”、单调布局与缺失自检/术语对照）。
