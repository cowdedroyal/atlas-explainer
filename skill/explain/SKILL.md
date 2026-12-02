---
name: explain
description: 因仓制宜、说人话、省 Token 的三栏「活体动画 + 最小符号单位 IO 铁证 + 全仓生词卡」讲解引擎：左栏用带状态跳变（patch/append/badge）的动画与松弛学长口播跨函数讲透「from A to B」全局与亮点；右栏直接调度 code-atlas 的最小符号单位（function/method/field）用全片贯穿例子画成「输入框 → 调用式与步骤 → 输出框」的 B = f(A) 流向图，源码收在下面按步骤跳转；经 `codeatlas glossary apply` 与 `codeatlas card compile` 一步闭环落库。Use when the user asks to generate codemap and explainer animations (“生成 codemap 和讲解动画”, “做成讲解”, “讲清楚这个项目”), or wants to deeply understand an unfamiliar codebase.
---

# explain：活体流向动画 + 最小单位 IO 铁证 + 去黑话生词本引擎

> **第一性原理与左右分工铁律**：
> 1. **彻底解耦“机械逐句对应”，各司其职**：
>    - **左栏（动画 + 旁白）**：负责**跨函数讲清「from A to B」的全局流向与因果取舍**。旁白要像真学长坐旁边唠嗑一样松弛自然，**严禁为了迁就右栏代码而硬拗“你看右边这三行”，也严禁每帧复读“你看左上角 / 这里你可能会问”**！动画必须用 `patch` / `append` / `badge` 让框里的状态真跳变，绝不允许做成只会亮灯的静态框图！
>    - **右栏（最小单位 IO 铁证）**：以 **`code-atlas` 的最小符号单位（`function` / `method` / `field` / `class` / 文档 `section`）** 为原子积木！每帧只点名本步涉及的 **1–2 个最小符号单位 ID**，用全片同一个真实贯穿例子写出结构化的 **`call`（完整调用式，不许写 `(...)`）+ `gist`（一句话）+ `in`/`out` 对象框（`fields` 写当前函数读写的具体值，复杂对象用 `{v, sub}` 可展开，可选 `more` 补其余字段，严禁 `...` / `…` 省略号与中英夹杂）+ 2–3 个 `steps`（一句中文 + `match` 源码片段 + 读写了哪些字段）**——前端画成自上而下的 B = f(A) 流向图，支持一键展开完整字段、点开对应源码并跳去源码详情卡再返回。**严禁把 `in`/`out` 写成中英夹杂的长句，严禁出现 `...` 省略号，也严禁手写行号！**
> 2. **只读写 `.codemap/`**（草稿放仓库外临时目录），不要修改目标仓库任何源码，也不要跑目标仓库自身的测试套件。

## 两种触发模式

1. **首轮全套直出（默认）**：当尚无 `repo-blueprint` 时，一气呵成产出 **全仓生词本 + 1 张全局主骨架 (`repo-blueprint`) + Top 3–4 张硬核技术亮点 (`dec-01..04`) + 架构带读漫游**。
2. **按需增量追建**：当 `repo-blueprint` 已存在且用户追问某具体模块/问题时，保留已有卡片，补充生词（如有）并编译新增卡片。

---

## 四阶段极简多代理工作流

### 阶段 1：语义底座就绪 + 轻量并发探矿（严格限次，完事即关！）
1. 若尚无 `.codemap/regions.yaml`，先按 `codeatlas` 技能完成 `scan` → `regionize` → 核心 `relations` 与 `notes`。
2. **并发探矿**（并发拉起 **2–3 个只读子代理**；**硬约束：每个探矿子代理最多执行 ≤5 次 `codeatlas show <id> --code` 查询即立刻返回结论，严禁全仓乱搜**）：
   - **探矿员 A**：找 1 个原生贯穿例子（`README` / `examples/` / `tests/`），摸清主骨架 5–7 站涉及的**精确最小符号单位 ID（`path#Symbol`）**以及该例子在每站的真实输入输出值变化。
   - **探矿员 B & C**：结合 [references/routes.md](references/routes.md) 挖出 **Top 3–4 个真·技术亮点**（平庸死法 → 破局巧思与真实代价 `[有据/推演]` → 对应的最小符号单位 ID），顺手收集代码中最让人眼生的 **15–25 个本仓专有类名/字段名/参数名**。
   - **必做**：收齐结果后**立即释放/关闭所有探矿子代理**，腾空全部并发槽位！

### 阶段 2：主代理定分集任务单 + 落库全仓共享「去黑话生词本」
1. **写 1 份 `glossary.yaml` 并执行 `codeatlas glossary apply -f <glossary.yaml> -r <repo>`**（格式见 [references/builder.md](references/builder.md) §一）：
   - 覆盖核心代码里反复出现的 15–25 个本仓专有字段/类型（如 `input_guardrails`、`RunItem`、`_generated_items`、`download_slot`）；
   - **严禁字面直译糊弄**（必须写清：**① `shape` 内存里装的什么数据结构/函数；② `what` 大白话用途；③ `example` 仓库里的真实例子**；`target` 可省略由工具自动关联定义）。
2. 主代理拟定 **15 行简明分集任务单**（锁定**全片唯一贯穿主角例子与具体参数值**、确定 `0. repo-blueprint` 与 `dec-01..04` 各集的标题、透镜与核心最小符号单位 ID 清单，**不要写重复的 `script.md`**）。

### 阶段 3：并发写单文件 `<card-id>.yaml` 卡稿 + `codeatlas card compile` 一步校验
在仓库外临时目录建 `<tmp>/specs/`，并发拉起 Builder 子代理（每集 1 个，若并发槽满则分两批满速跑；规范与标尺见 [references/builder.md](references/builder.md) §二、§三）：
- 每个子代理只写 **1 个 `<tmp>/specs/<card-id>.yaml`**（5–9 帧按机制复杂度自然舒展，别硬压成干瘪 6 帧）：
  1. **活体左图动画**：混用 `record` / `list` / `box` / `chip` 区分主次，**至少 2–4 帧使用 `patch`（刷新框内键值）、`append`（追加列表项）或 `badge`（状态角标）** 让状态真正在图上跑起来（纯亮灯静态图会被编译器直接拦截报错！）；
  2. **松弛聊天口播（`detail`，110–210 字）**：按 [references/builder.md](references/builder.md) §二标尺写出有呼吸感的人话短句，直接点明关键函数/字段名，禁套模板开头、禁多分号排比；
  3. **B = f(A) 流向图（`units`，每帧 1–2 个最小符号单位）**：填精确 `symbol: "path#Symbol"` + `call` + `gist` + 拿贯穿例子填实的 `in`/`out` 对象框 + 2–3 个 `steps`（格式与铁律见 [references/builder.md](references/builder.md) §三）；
  4. 主骨架配 `opening_quiz` + `brief`；亮点卡配齐 `tradeoff` + 2 道 `quizzes` + `brief`。
- 子代理写完只跑 **1 条命令**自检到 `"ok": true`：
  ```bash
  codeatlas card compile <tmp>/specs/<card-id>.yaml -r <repo>
  ```

### 阶段 4：主代理 1 条命令全自动汇总落库 + 建带读路线 + 构建站点
```bash
codeatlas card compile <tmp>/specs -r <repo> --apply --tour   # 自动统一 <ex-map>、落库全部卡片并生成架构漫游！
codeatlas build -r <repo>
```
按 [references/reviewer.md](references/reviewer.md) 快速核对无误后向用户汇报。

## 参考文档
- [references/routes.md](references/routes.md)：主骨架 + Top 亮点选点标准与 4 种因仓制宜透镜。
- [references/builder.md](references/builder.md)：全仓生词本规范、v6 真人松弛口语标尺、活体动画与单文件 B = f(A) 流向图 `<card-id>.yaml` 模板。
- [references/reviewer.md](references/reviewer.md)：反黑话、反静态灯箱图与口语语感门禁。
