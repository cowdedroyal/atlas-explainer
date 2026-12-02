# atlas-explainer

<div align="center">

**Self-contained, CSP-sandboxed visual explainer cards for [Code Atlas](https://github.com/cowdedroyal/code-atlas).**

[![Live Map](https://img.shields.io/badge/Live_Map-GitHub_Pages-2563eb?style=for-the-badge&logo=githubpages&logoColor=white)](https://cowdedroyal.github.io/atlas-explainer/)
[![Code Atlas](https://img.shields.io/badge/Viewer-Code_Atlas-0f172a?style=for-the-badge&logo=github&logoColor=white)](https://cowdedroyal.github.io/code-atlas/)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)](pyproject.toml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-16a34a?style=for-the-badge)](LICENSE)

**English** | [简体中文](README.zh-CN.md)

[Explore Live Map](https://cowdedroyal.github.io/atlas-explainer/) · [Try It](#try-it) · [Component Kit](#writing-a-card) · [Install Agent Skill](#install-the-skill) · [Host Protocol](#host-protocol)

</div>

<p align="center">
  <img src="docs/images/overview-map.png" alt="atlas-explainer mapped by Code Atlas" width="100%" />
</p>

> Turn *"I don't understand how this part of the code works"* into a clickable, narrated, zero-network visual page stored right inside `.codemap/explainers/<id>/` — so the next reader never has to ask again.

---

## Visual Showcase

### 1. Live `<ex-scene>` Diagrams + Synced Code Flow

Authored as compact YAML (`record`, `list`, `box`, `chip` primitives with step-by-step diffs), baked into a few kilobytes of JSON, and rendered as crisp themed SVG with inline non-autoplay read-aloud (`🔊`) and synced `B = f(A)` code cards in Code Atlas.

<p align="center">
  <img src="docs/images/explainer-unitflow.png" alt="Live ex-scene diagram paired with synced UnitFlow code cards" width="100%" />
</p>

### 2. Widescreen Cinema Playback

Any card with a scene or stepper gets a **Cinema Mode** (`放映`) with synchronized speech synthesis (or baked Opus narration), frame stepper, and `⏮ Prev / Next ⏭` episode switching across the whole tour — completely offline inside a strict CSP sandbox.

<p align="center">
  <img src="docs/images/cinema-mode.png" alt="atlas-explainer Cinema Mode with episode navigation" width="100%" />
</p>

---

## How a Card Travels from YAML to Sandbox

```mermaid
flowchart LR
  Src["card.yaml + index.html\n+ media/scenes/*.yaml / *.vl.json"] --> Bake["atlas-explainer bake\nRender scenes, Vega-Lite SVGs & sprites"]
  Bake --> Lint["atlas-explainer lint\nZero external URLs, no author JS,\n120 KB content & 100 KB kit caps"]
  Lint --> Pack["atlas-explainer pack\nInline kit + media registry +\nhash-based CSP (no unsafe-eval)"]
  Pack --> Host["Code Atlas Reading Layer\n<iframe sandbox='allow-scripts'>\npostMessage theme / step / nav"]
```

A **card** is a small directory under `.codemap/explainers/<id>/`:

```text
card.yaml    who asked what, and which files/symbols/regions the card explains
index.html   the explanation: one self-contained page written with the component kit
media/       optional authored YAML scenes, Vega-Lite specs, and baked JSON manifests
```

### Repository Map

| Path | Responsibility |
|---|---|
| `src/atlas_explainer/card.schema.json` | JSON Schema of `card.yaml` (kit 1) |
| `src/atlas_explainer/kit/v1.css`, `v1.js` | Component kit: `<ex-scene>`, `<ex-qa>`, `<ex-table>`, `<ex-flow>`, `<ex-compare>`, `<ex-anim>`, `<ex-chart>`, inline read-aloud & Cinema player |
| `src/atlas_explainer/kit/audit.mjs` | Real-Chrome geometry auditor (overlaps, clipping, font minimums, Cinema fill) |
| `src/atlas_explainer/pack.py`, `cli.py` | `lint` (safety & schema gate), `bake` (scenes/charts/frames), `pack` (inline kit + media + CSP) |
| `src/atlas_explainer/media.py` | Compiles authored scene YAML, Vega-Lite charts, and Motion Canvas / Manim frames |
| `src/atlas_explainer/media/vendor/` | Vendored Vega + `vega-interpreter` runtime (BSD-3, runs without `unsafe-eval`) |
| `skill/explain/` | Agent Skill for designing, parallel-building, and auditing explainer suites |
| `preview/host.html` | Standalone sandboxed host harness for previewing packed cards |
| `examples/` | Lint-passing reference cards demonstrating every component |

Receiving cards — anchor resolution, staleness tracking, `build`, and the 3-pane viewer — lives in [Code Atlas](https://github.com/cowdedroyal/code-atlas). Both repositories share only the manifest schema and the [Host protocol](#host-protocol). Design doc: [code-atlas/docs/explainer-design.md](https://github.com/cowdedroyal/code-atlas/blob/main/docs/explainer-design.md).

---

## Try it

```bash
uv sync                                    # lint/pack only
uv sync --extra media                      # + bake: pillow, vl-convert, imageio-ffmpeg
uv run atlas-explainer bake examples       # only needed after editing media sources
uv run atlas-explainer lint examples
uv run atlas-explainer pack examples -o dist/cards
uv run python -m http.server 8790          # open http://localhost:8790/preview/host.html
uv run pytest
```

---

## Install the skill

`skill/explain/` is a plain Agent Skills folder. Copy it alongside the `codeatlas` skill:

```bash
cp -r skill/explain ~/.claude/skills/explain          # Claude Code
cp -r skill/explain <repo>/.agents/skills/explain     # per-repository / other agents
```

Then ask your agent to explain a repository or flow (e.g. *"把这条流程做成讲解"* / *"make this flow explainable"*). It pairs with `codeatlas` to produce a connected function-level tour and zero-ellipsis step-through cards, validated by real-Chrome geometry auditing (`audit.mjs`).

---

## Writing a card

The page links the kit through two fixed placeholders and contains no author `<script>`:

```html
<link rel="stylesheet" href="atlas-kit:1.css">
…
<script src="atlas-kit:1.js"></script>
```

| Element | Purpose |
|---|---|
| `<ex-scene src="atlas-media:name" source="…" caption="…">` | **(Default)** Click-through live SVG diagram with `record`/`list`/`box`/`chip` primitives, state diffs, inline read-aloud, and Cinema playback |
| `<ex-qa q="reader's question">…</ex-qa>` | Question-and-answer chapter block |
| `<ex-table source="real" origin="…" at="…"><table>…</table></ex-table>` | Data sample (`source` is required: `real` with `origin`, or `illustrative` with warning badge) |
| `<ex-flow><ex-stage title tag><ex-in>…</ex-in><ex-out>…</ex-out><ex-why>…</ex-why></ex-stage></ex-flow>` | Numbered, collapsible input → output → rationale pipeline stages |
| `<ex-compare><ex-before>…</ex-before><ex-after>…</ex-after></ex-compare>` | Inline word-level before/after diff |
| `<ex-chart src="atlas-media:name" source="…" caption="…" interactive>` | Baked Vega-Lite chart (dual-theme SVG, plus CSP-safe interactive Vega view) |
| `<ex-anim src="atlas-media:name" source="…" caption="…" loop>` | Baked frame sprite sheet from Motion Canvas / Manim / video (for continuous motion only) |
| `<a href="atlas://path/to/file.py#symbol">` | Asks the host viewer to navigate directly to that symbol on the map |

<details>
<summary><strong>Security Gates, Media Budgets & Baking Recipes</strong></summary>

### Lint & Safety Guarantees
`pack.lint_card` strictly rejects:
- Any author `<script>` or inline event handler (`onclick`, `onload`, …)
- Network APIs, `iframe`, `object`, `form`, `base`, external URLs (`http(s):`, `//`, `file:`, `javascript:`), or CSS `@import` / external `url()`
- Tables missing a declared `source`
- Missing or stale `atlas-media:` manifests
- Authored HTML exceeding **120 KB** (the inlined kit is budgeted separately at **≤ 100 KB**, and baked media has a **2 MB** budget)

### Baking Media

```bash
uv run atlas-explainer bake path/to/card            # compile scenes, charts, and frames
uv run atlas-explainer bake path/to/card --only flow
uv run atlas-explainer lint path/to/card            # verify baked manifests match sources
```

- A scene is typically **3–6 KB**, stays searchable and theme-aware, and lets readers pause on any step.
- Custom `run` commands in `media/bake.yaml` are refused unless opted in via `--allow-run` (or `ATLAS_EXPLAINER_ALLOW_RUN=1`).
- Interactive Vega charts execute through `vega-interpreter` (no `new Function`), so the card's CSP requires neither `'unsafe-eval'` nor `'unsafe-inline'`.
- Full scene schema & recipes: [skill/explain/references/builder.md](skill/explain/references/builder.md).

</details>

---

## Neural narration

A card with a stepper or a scene gets a **放映** button: it plays every frame, reads the caption, and advances when
the clip ends. Without extra files it uses the reader's device voice. To use a natural voice instead, bake one clip per
frame into `media/narration.json`:

```bash
uvx edge-tts --list-voices
uv run python scripts/narrate_scene.py path/to/card --voice zh-CN-XiaoxiaoNeural --rate +8%
```

The script speaks each scene step's title + detail with [edge-tts](https://github.com/rany2/edge-tts), re-encodes the
clips to 16 kbps Opus (so six steps stay around 150 KB), and writes one `data:audio/ogg` URI per frame. Playback is
then fully offline; `media-src data:` is the only CSP addition. Re-run the script after editing a step's text.

On Edge, the browser also exposes the online natural voices (晓晓、云希、云健、晓伊、云扬、云夏) through
`speechSynthesis`, so the screening bar shows a voice picker and uses them directly — no baking needed. Chrome only
exposes the local SAPI voices; there a card with baked narration keeps using it and the picker is hidden.

[`examples/renderer-imports`](examples/renderer-imports) contains real Motion Canvas PNG exports and a Manim MP4,
with their scene source. Video sampling preserves source duration; the sheet grid bounds both dimensions and
decoded memory. Media validation rejects missing images, escaping paths, active SVG and external resource URLs.
Static SVG is displayed as an inert image, and standalone interactive pages retain the runtime's BSD notices.

For the browser regression check, pack the examples and run
`node scripts/check_media_browser.cjs <packed-dir>` with Playwright installed. `PLAYWRIGHT_MODULE` can point at an
existing Playwright module and `CHROMIUM_EXECUTABLE_PATH` at an existing Chromium executable.

---

## Host protocol

The viewer runs the packed page in `<iframe sandbox="allow-scripts">` (no `allow-same-origin`); the page's own CSP forbids
all network access and allows only the hashes of the scripts pack inlined. Messages, all via `postMessage`:

| Direction | Message |
|---|---|
| host → card | `{type:"atlas:theme", theme:"light"\|"dark", lang:"zh", scale:1.0}` |
| host → card | `{type:"atlas:nav", prev:{id,title}\|null, next:{id,title}\|null, index:number, total:number}` |
| host → card | `{type:"atlas:cinema", on:boolean}` |
| card → host | `{type:"atlas:ready", kit:1}` after load |
| card → host | `{type:"atlas:height", height:<px>}` whenever the content size changes |
| card → host | `{type:"atlas:step", step, total, title, code}` when the reader changes scene step |
| card → host | `{type:"atlas:nav-card", id:"<card-id>"}` when switching episodes in Cinema mode |
| card → host | `{type:"atlas:open", target:"<path>#<symbol>"}` when an `atlas://` link is clicked |

Without a host the card follows the system light/dark preference.

`preview/host.html` loads a card with `fetch` + `iframe.srcdoc` rather than `iframe.src`: the viewer is a static site
and needs no extra route, and some embedded browsers refuse to navigate sub-frames by URL. A `srcdoc` document also
inherits the embedding page's CSP, so the viewer's own policy must not be stricter than the card's.

---

## License

Apache-2.0 — see [LICENSE](LICENSE).
