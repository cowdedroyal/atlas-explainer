---
name: explain
description: 因仓制宜、说人话的代码动画讲解引擎：第 1 步先诊断仓库物种、给出 30 秒「选题点菜单」停下等用户拍板粗细；第 2 步先写纯口语指图逐字稿（`.codemap/script.md`）洗掉书面装腔词，再原样搬进 `<ex-scene>` 活体动画并通过 `codeatlas card validate`（含真实 Chrome 几何审计）闭环落库。Use when the user asks to generate codemap and explainer animations (“生成 codemap 和讲解动画”, “做成讲解”, “讲清楚这个项目”), or wants to deeply understand an unfamiliar codebase.
---

# explain：30 秒因仓点菜 + 真人指图口播动画

> **核心原则**：每个代码仓库的灵魂不一样，**严禁用同一套八股模板去套所有项目**；边写 YAML 边憋台词必出“端着的说明书腔”，**必须先写纯人话逐字稿，再配动画 YAML**。排版防叠字、防穿线、禁分号排比与长代码表达式全部由 `codeatlas card validate` 自动把关。本任务只读写 `.codemap/`（草稿放仓库外临时目录），**不要修改目标仓库源码，也不要跑目标仓库自身的 `tox` / `pre-commit` / 源码测试套件**。

## 三步执行工作流

### 第 1 步：诊断仓库画像 → 发「30 秒选题点菜单」并停下等用户拍板
1. 若仓库尚无 `.codemap/regions.yaml`，先按 `codeatlas` 技能完成 `scan` → `regionize` → 核心 `relations` 与 `notes`。
2. 读 `README`、`examples/`、`docs/` 及 3–6 个核心源码文件（`codeatlas show <id> --code -r <repo>`），判断**这个仓库真正让人卡住或拍案叫绝的点在哪**，按需从 [references/routes.md](references/routes.md) 挑选匹配的**讲解透镜**（数据/张量变形、循环与状态调度、路线/原语取舍、边界契约与防坑——可混搭，绝不强行凑齐同一种结构）。
3. 在对话里直接输出一份 **≤15 行的「30 秒讲解点菜单」**：
   - **一句话说清它在干嘛**（纯大白话，不拽架构黑话）；
   - **贯穿全片的 1 个仓库原生例子**（从仓库自带 `examples/` / `tests/` / `README` 里挑真实输入输出）；
   - **建议讲解目录（1 张全景 + 3–5 集核心卡）**：每集写清 `[透镜 · 建议粗细（简讲 4–6 帧 / 精讲 8–10 帧）]` + 这一集到底讲透什么真问题；
   - **默认略过的杂活区**：明确列出不浪费动画篇幅的外围样板模块。
4. **硬停顿（必守！）**：问用户一句 *“直接按这个开画，还是哪一集想拆更细 / 删掉 / 补充你想问的点？”* 然后**立即结束本轮回复等待用户拍板**。（仅当用户在提示词里明确要求“不用确认直接生成 / 全自动跑完”时，才免停顿直接进第 2 步。）

### 第 2 步：先写纯口语分镜逐字稿 `.codemap/script.md`（严禁先碰 YAML！）
用户确认或调整菜单后，**第一步只允许写 `.codemap/script.md`**（格式与语感标尺见 [references/builder.md](references/builder.md) §一）：
- 脱离一切 YAML/HTML 标签束缚，把自己当成**坐在用户旁边、手指着屏幕聊天的懂行学长**，逐集逐帧写出 `[画面变化]` 与 `[口播台词]`（简讲 4–6 帧，精讲 8–10 帧，每帧 90–220 字把一件事聊透，不硬凑帧也不压成电报体）。
- 写完立刻按 [references/reviewer.md](references/reviewer.md) §1 **出声朗读洗稿**：把书面端着词、分号排比句、打哑谜代称、强行凑的生活比喻全部洗干净，再进入第 3 步。

### 第 3 步：转 `<ex-scene>` 活体动画 + `validate` 几何闭环 + 建漫游
1. 照 `.codemap/script.md` 在草稿目录依次生成 `repo-blueprint`（`kind: blueprint`）与各核心卡（`kind: decision`，4–12 帧弹性匹配复杂度）：
   - **`steps[i].detail` 必须原样搬运 `script.md` 里洗好的人话台词**，严禁在写 YAML 时把句子重新缩写成干瘪的书面提纲！
   - 页面组件按本集内容**按需选配**（见 [references/builder.md](references/builder.md) §三），不为凑模板硬塞无关区块。
2. 每张卡必跑闭环：
   ```bash
   codeatlas card bake <draft-dir>
   codeatlas card validate <draft-dir> -r <repo>   # 静态反装腔检查 + 数字核对 + 真实 Chrome 几何防叠字审计
   # 若 ok: false，按报错修好再重新 bake → validate，直到 ok: true
   codeatlas card apply <draft-dir> -r <repo>
   ```
3. 写入 1 条 `mode: "architecture"` 漫游串起全部卡片（见 [references/routes.md](references/routes.md) §三），按 [references/reviewer.md](references/reviewer.md) §2 抽检文字稿，最后执行 `codeatlas build -r <repo>` 收口汇报。

## 参考文档
- [references/routes.md](references/routes.md)：因仓制宜的 4 种讲解透镜、30 秒点菜单模板、架构漫游 JSON。
- [references/builder.md](references/builder.md)：「去端着」真人指图语感标尺、`.codemap/script.md` 写法、`<ex-scene>` 原语与模块化页面结构。
- [references/reviewer.md](references/reviewer.md)：`script.md` 口语去端着门禁 + 成品抽检门禁。
