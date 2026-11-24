---
name: explain
description: 用“目标仓库原生真实故事 + 0→1 因果接力的活体数据动画（8–10 帧/卡）+ 大白话/专业术语双轨对照”把陌生仓库讲透：1 张极简骨架蓝图（Blueprint）+ 3–5 张深度演进决策卡（使用 record/list 活体组件 + 流向箭头 + 多样布局），既听得懂又学得会专业表达。Use when the user asks to generate codemap and explainer animations (“生成 codemap 和讲解动画”, “做成讲解”, “沉淀设计”), asks how a repo is designed, or wants to deeply own an unfamiliar codebase.
---

# explain：原生故事驱动、8–10 帧深演机制、大白话 ↔ 专业术语双轨对照

## 北极星体验（验收标准）

读者看完这套地图和动画后，应该同时获得两样东西：
1. **真懂骨架与流转**：能在白板上画出一个具体请求从头到尾经过的核心数据结构变化，清楚“如果从零造一个 100 行最小版，哪 3–5 个核心机制是骨架，其余都是外围插件或工程杂活”；
2. **会专业表达、能指挥 Agent**：既用大白话彻底看懂了内部机制，又通过对照表记住了对应的架构术语与面试讲法，且能直接给 Code Agent 下精准的修改指令（清楚契约与入口）。

## 核心结构：1 个原生故事 + 1 张骨架蓝图 + 3–5 张深度演进卡

| 层级 | 卡片 `id` & `kind` | 数量 | 帧数 | 核心任务 |
|---|---|---|---|---|
| **第 0 站：100 行骨架蓝图** | `repo-blueprint` (`blueprint`) | **1 张** | **5–7 帧** | 从**目标仓库原生示例**定下全仓唯一主角故事；划清三圈：**① 100 行核心骨架（3–5 块）**、**② 外围扩展插件（不进主线）**、**③ 工程杂活黑盒** |
| **第 1–5 站：0→1 深度演进卡** | `dec-01` .. `dec-05` (`decision`) | **严格 3–5 张** | **8–10 帧/张** | **压缩铺垫、拉长正片**：前 2 帧承接上站状态+演朴素撞墙，**中间 5–6 帧把核心机制内部字段流转/转换/恢复细节演细**，最后 1–2 帧讲代价边界并预告下一堵墙 |
| **按需下钻** | `drilldown` | **默认 0 张** | 5–8 帧 | 绝不预生成！外围大模块或局部函数仅在用户追问时按需生成 |

## 七条硬门禁（违反任意一条即打回）

1. **必须从目标仓库原生挖故事（严禁照搬外来或 Skill 示例！）**：
   - 先读目标仓库自己的 `README.md`、`examples/`、`tests/`，挖出 **1 个最典型、带真实字段/URL/参数的业务用例**作为全仓唯一主角故事。
2. **严格状态接力 + 首尾桥接（消除割裂感）**：
   - `dec-0(k+1)` 的第 1 帧必须**原样继承 `dec-0k` 结束时的真实状态/清单快照**（编号连续推进，绝不每张卡都从 `[0]` 重来！）。
   - 每张卡开头用 1 句写明“上一站留下了什么 → 这一站新遇到什么问题”；最后 1 帧预告下一站即将撞上的墙。
3. **8–10 帧深演正片（禁止 6 帧一笔带过！）**：
   - 前 2 帧快讲“新需求 + 朴素写法怎么撞墙”；
   - **中间 5–6 帧必须演细内部机制**：不要只写“翻译成厂商格式 / 落盘后可恢复”，要真的演出 **具体哪两个字段映射、中断时改了哪个字段、恢复时为什么跳过已执行步骤、队列/中间件如何逐层传递**！
4. **活体数据组件 + 流向箭头 + 版式多样化**：
   - 每张 `dec-*` 卡必须使用 `kind: record` 或 `kind: list`（配 `patch` / `append` / `pop`）演出真实数据变化；
   - **每张场景必须画带标签的 `edges` 流向箭头**，禁止孤立摆框；
   - **3–5 张演进卡必须至少混用 2–3 种布局**（对照撞墙用 `split`、多阶段流转/格式转换用 `flow`、架构分层用 `layers`、状态/矩阵映射用 `grid`），禁止全仓清一色 `split`！
5. **双轨表达：大白话演动画 + 底部「专业表达对照表」**：
   - 放映字幕坚持大白话讲透（每帧最多引入 1 个真实代码名，禁止一句甩 3 个未解释标识符）；关键帧标题可括号标注标准术语（如 `5. 翻译只留在最外层（防腐层 ACL）`）。
   - **每张卡动画下方必须附一张「专业表达对照表」**：列清楚 `大白话机制 | 专业架构术语 | 面试怎么一句讲清`。
6. **严控 3–5 张核心骨架卡 + 附「指挥 Agent 改这里」操作卡**：
   - 外围大模块不许挤进核心主线；卡片最底部放 1 块 `<ex-brief>` 写清“不能破的契约”和“改需求让 Agent 动哪 1–2 个入口”。
7. **1 轮总审收口**：
   - 全套卡 `bake` → `validate` → `apply` 后，按 [references/reviewer.md](references/reviewer.md) 做 **1 轮**总审（最多修 1 轮），然后 `codeatlas build`。

## 标准工作流

当用户说“按 `codeatlas` 和 `explain` skill 生成 codemap 和讲解动画”时，**直接执行到底**：

1. **确保语义地图就绪**：若尚无 `.codemap/regions.yaml`，先按 `codeatlas` 技能完成 `scan` → `regionize` → 顶层 `relations` 与核心区域 `notes`。
2. **原生故事挖掘 + 三圈骨架盘点**（见 [references/routes.md](references/routes.md)）：
   - 读目标仓库 `README.md`、`examples/`、`tests/` 与核心源码（`codeatlas show --code`）；
   - 定下 **① 目标仓库原生主角故事**、**② 3–5 个因果接力的核心机制（规划好每站交接的状态快照与各自布局）**、**③ 外围扩展与工程杂活清单**。
3. **写卡、烘焙、校验、落库**（见 [references/builder.md](references/builder.md)）：
   - 在仓库外临时目录生成 `repo-blueprint` + `dec-01` .. `dec-0N`（N = 3..5）；
   - 逐张执行 `codeatlas card bake` → `codeatlas card validate -r <repo>` → `codeatlas card apply -r <repo>`。
4. **建 1 条因果演进架构漫游**（`mode: "architecture"`，严格对应蓝图 → `dec-01..0N`）。
5. **1 轮深度总审**（[references/reviewer.md](references/reviewer.md)），修完阻塞项后 `codeatlas build -r <repo>` 并汇报。

## 参考文档

- [references/routes.md](references/routes.md)：跨领域原生故事挖掘、三圈骨架切分、状态接力规划与架构漫游建法。
- [references/builder.md](references/builder.md)：8–10 帧深度节奏、`record`/`list` + `edges` + 多布局 YAML 范例、专业表达对照表模板。
- [references/reviewer.md](references/reviewer.md)：1 轮总审门禁清单。
