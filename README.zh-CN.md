# atlas-explainer

<div align="center">

**为 [Code Atlas](https://github.com/cowdedroyal/code-atlas/blob/main/README.zh-CN.md) 打造的零外链、CSP 沙箱隔离交互式代码讲解卡引擎。**

[![在线地图](https://img.shields.io/badge/在线地图-GitHub_Pages-2563eb?style=for-the-badge&logo=githubpages&logoColor=white)](https://cowdedroyal.github.io/atlas-explainer/)
[![配套阅读器](https://img.shields.io/badge/阅读器-Code_Atlas-0f172a?style=for-the-badge&logo=github&logoColor=white)](https://cowdedroyal.github.io/code-atlas/)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)](pyproject.toml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-16a34a?style=for-the-badge)](LICENSE)

[English](README.md) | **简体中文**

[查看本仓在线地图](https://cowdedroyal.github.io/atlas-explainer/) · [快速试用](#快速试用) · [组件套件](#编写讲解卡) · [安装 Agent 技能](#安装-agent-技能) · [宿主通信协议](#宿主通信协议)

</div>

<p align="center">
  <img src="docs/images/overview-map.png" alt="使用 Code Atlas 呈现的 atlas-explainer 全仓语义地图" width="100%" />
</p>

> 把「这一段代码到底怎么跑起来的」沉淀成一张可点击、可朗读、可自动放映、完全离线的可视化讲解单页，存放在仓库 `.codemap/explainers/<id>/` 下随 Git 流转，让后来的读者一眼看懂。

---

## 视觉与交互亮点

### 1. 活体 `<ex-scene>` 状态动画 + 同步代码数据流

用轻量 YAML 声明 `record` / `list` / `box` / `chip` 状态节点与逐帧变化，烘焙成几 KB 的清单，在浏览器中渲染为随主题切换的活体 SVG 动画；支持左栏 **🔊 单帧非自动推进朗读**，并在 Code Atlas 中与右栏 `B = f(A)` 具象代码卡片实时联动。

<p align="center">
  <img src="docs/images/explainer-unitflow.png" alt="活体 ex-scene 动画与右栏 UnitFlow 代码卡片联动效果" width="100%" />
</p>

### 2. 宽屏自动放映模式（Cinema Mode）

所有包含场景或步骤器的讲解卡均自动获得全屏 **放映** 能力：同步语音朗读（支持浏览器音色与离线烘焙 Opus 神经配音）、逐帧控制，以及 **⏮ 上一集 / 下一集 ⏭** 跨卡连续播放，全程运行在严格 CSP 沙箱中。

<p align="center">
  <img src="docs/images/cinema-mode.png" alt="atlas-explainer 宽屏自动放映模式与上下集导航" width="100%" />
</p>

---

## 一张讲解卡如何变成离线安全单页

```mermaid
flowchart LR
  Src["card.yaml + index.html\n+ media/scenes/*.yaml / *.vl.json"] --> Bake["atlas-explainer bake\n烘焙活体场景、双主题 Vega 图表与雪碧图"]
  Bake --> Lint["atlas-explainer lint\n零外链、禁作者 JS、\n120 KB 内容与 100 KB 套件预算门禁"]
  Lint --> Pack["atlas-explainer pack\n内联套件 + 媒体注册表 +\n按脚本哈希签发 CSP（无需 unsafe-eval）"]
  Pack --> Host["Code Atlas 阅读层\n<iframe sandbox='allow-scripts'>\npostMessage 主题 / 帧同步 / 上下集切换"]
```

每张 **讲解卡** 都是 `.codemap/explainers/<id>/` 下的一个紧凑目录：

```text
card.yaml    记录问题、摘要以及这张卡锚定的文件/符号/分区
index.html   使用组件套件编写的自包含讲解正文
media/       可选：作者编写的场景 YAML、Vega-Lite 规格与烘焙后的 JSON 清单
```

### 仓库结构一览

| 路径 | 核心职责 |
|---|---|
| `src/atlas_explainer/card.schema.json` | `card.yaml` 清单 JSON Schema（kit 1） |
| `src/atlas_explainer/kit/v1.css`、`v1.js` | 组件套件：`<ex-scene>`、`<ex-qa>`、`<ex-table>`、`<ex-flow>`、`<ex-compare>`、`<ex-anim>`、`<ex-chart>`、单帧朗读与放映机 |
| `src/atlas_explainer/kit/audit.mjs` | 真实 Chrome 几何审计器（重叠、裁切、最小字号、宽屏放映留白检查） |
| `src/atlas_explainer/pack.py`、`cli.py` | `lint`（安全与结构闸门）、`bake`（媒体烘焙）、`pack`（内联套件 + 媒体 + CSP 合成单页） |
| `src/atlas_explainer/media.py` | 编译场景 YAML、Vega-Lite 图表以及 Motion Canvas / Manim 动画帧 |
| `src/atlas_explainer/media/vendor/` | 内置 Vega + `vega-interpreter` 运行时（BSD-3，无需 `unsafe-eval`） |
| `skill/explain/` | Agent 讲解技能：设计卡稿、并发编写与几何/口播复核 |
| `preview/host.html` | 独立沙箱宿主预览页（模拟 Code Atlas 阅读层消息协议） |
| `examples/` | 通过全部安全检查的官方示范卡片，覆盖所有组件 |

卡片锚点解析、源码变动过期检测、`build` 与三栏阅读器位于主仓库 **[Code Atlas](https://github.com/cowdedroyal/code-atlas/blob/main/README.zh-CN.md)**；两仓仅通过清单 Schema 与 [宿主通信协议](#宿主通信协议) 解耦协作。架构设计见 [code-atlas/docs/explainer-design.md](https://github.com/cowdedroyal/code-atlas/blob/main/docs/explainer-design.md)。

---

## 快速试用

```bash
uv sync                                    # 仅安装 lint / pack 依赖
uv sync --extra media                      # + 媒体烘焙依赖：pillow、vl-convert、imageio-ffmpeg
uv run atlas-explainer bake examples       # 修改媒体源文件后运行烘焙
uv run atlas-explainer lint examples       # 静态安全与结构检查
uv run atlas-explainer pack examples -o dist/cards
uv run python -m http.server 8790          # 浏览器打开 http://localhost:8790/preview/host.html
uv run pytest
```

---

## 安装 Agent 技能

`skill/explain/` 是标准 Agent Skills 目录，放在 `codeatlas` 技能同级即可使用：

```bash
cp -r skill/explain ~/.claude/skills/explain          # Claude Code
cp -r skill/explain <repo>/.agents/skills/explain     # 仓库级 / 其他 Agent
```

随后只需对 Agent 说「把这条流程做成讲解」或「给这个仓库做一套中文动画讲解卡」，配合 `codeatlas` 即可自动生成函数级漫游路线、零省略号具象数据流卡片，并通过真实浏览器几何审计（`audit.mjs`）。

---

## 编写讲解卡

卡片正文通过两个固定占位符引入套件，正文内严禁出现作者自定义 `<script>`：

```html
<link rel="stylesheet" href="atlas-kit:1.css">
…
<script src="atlas-kit:1.js"></script>
```

| 组件标签 | 用途 |
|---|---|
| `<ex-scene src="atlas-media:name" source="…" caption="…">` | **（默认首选）** 可逐帧点击的活体 SVG 状态图，支持 `record`/`list`/`box`/`chip`、状态跳变、单帧朗读与全屏放映 |
| `<ex-qa q="读者问题">…</ex-qa>` | 问答式讲解章节 |
| `<ex-table source="real" origin="…" at="…"><table>…</table></ex-table>` | 数据样本表（必须声明 `source`：`real` 需标注来源 `origin`，`illustrative` 会显示示意徽标） |
| `<ex-flow><ex-stage title tag><ex-in>…</ex-in><ex-out>…</ex-out><ex-why>…</ex-why></ex-stage></ex-flow>` | 可折叠、带编号的「输入 → 输出 → 原因」阶段流 |
| `<ex-compare><ex-before>…</ex-before><ex-after>…</ex-after></ex-compare>` | 词级前后对比高亮 |
| `<ex-chart src="atlas-media:name" source="…" caption="…" interactive>` | 烘焙后的 Vega-Lite 图表（明暗双主题 SVG，可选无 `unsafe-eval` 交互视图） |
| `<ex-anim src="atlas-media:name" source="…" caption="…" loop>` | 由 Motion Canvas / Manim / 视频烘焙的雪碧图动画（仅用于连续动态） |
| `<a href="atlas://path/to/file.py#symbol">` | 通知宿主阅读器在地图中直接跳转到目标符号 |

<details>
<summary><strong>安全闸门、体积预算、媒体烘焙与神经配音</strong></summary>

### 静态安全与体积预算
`pack.lint_card` 会自动拦截以下风险：
- 任意作者 `<script>` 或内联事件处理器（`onclick`、`onload` 等）
- 网络 API、`iframe`/`object`/`form`/`base`、所有外链（`http(s):`、`//`、`file:`、`javascript:`）以及 CSS `@import` / 外部 `url()`
- 未声明 `source` 的表格，以及未烘焙或已过期的 `atlas-media:` 引用
- 作者正文体积超过 **120 KB**（内联套件独立限额 **≤ 100 KB**，烘焙媒体独立限额 **2 MB**）

### 媒体烘焙与离线神经配音

```bash
uv run atlas-explainer bake path/to/card            # 编译场景、图表与雪碧图
uv run atlas-explainer lint path/to/card            # 校验烘焙结果与源文件一致
uvx edge-tts --list-voices
uv run python scripts/narrate_scene.py path/to/card --voice zh-CN-XiaoxiaoNeural --rate +8%
```

- 在 Edge 浏览器中可直接调用在线自然神经音色（晓晓、云希、云健等）无需烘焙；在 Chrome 或离线环境下，可通过 `narrate_scene.py` 编码为 16 kbps Opus 内联到 `media/narration.json`（6 步约 150 KB）。
- `media/bake.yaml` 中的自定义 `run` 命令默认禁止执行，仅在明确传入 `--allow-run`（或 `ATLAS_EXPLAINER_ALLOW_RUN=1`）时放行。
- 完整场景语法与配方见 [skill/explain/references/builder.md](skill/explain/references/builder.md)。

</details>

---

## 宿主通信协议

阅读层将打包单页运行在 `<iframe sandbox="allow-scripts">`（不开启 `allow-same-origin`）内，并由卡片自身的 CSP 彻底禁止联网、仅按哈希放行内联套件脚本。宿主与卡片完全通过 `postMessage` 通信：

| 方向 | 消息载荷 |
|---|---|
| 宿主 → 卡片 | `{type:"atlas:theme", theme:"light"\|"dark", lang:"zh", scale:1.0}` |
| 宿主 → 卡片 | `{type:"atlas:nav", prev:{id,title}\|null, next:{id,title}\|null, index:number, total:number}` |
| 宿主 → 卡片 | `{type:"atlas:cinema", on:boolean}` |
| 卡片 → 宿主 | `{type:"atlas:ready", kit:1}` 加载完成 |
| 卡片 → 宿主 | `{type:"atlas:height", height:<px>}` 内容高度变化 |
| 卡片 → 宿主 | `{type:"atlas:step", step, total, title, code}` 场景切换步骤时同步右侧代码流 |
| 卡片 → 宿主 | `{type:"atlas:nav-card", id:"<card-id>"}` 自动放映模式下切换上一集 / 下一集 |
| 卡片 → 宿主 | `{type:"atlas:open", target:"<path>#<symbol>"}` 点击 `atlas://` 链接跳转源码 |

---

## 开源协议

Apache-2.0 — 详见 [LICENSE](LICENSE)。
