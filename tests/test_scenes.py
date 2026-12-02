"""Scenes: a click-through diagram drawn by the kit, with no media extra and no renderer."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from atlas_explainer.cli import main
from atlas_explainer.media import BakeError, bake_card, normalize_scene, validate_scene
from atlas_explainer.pack import lint_card, load_media, pack_card

HEAD = """<!doctype html>
<html><head><meta charset="utf-8"><title>demo</title>
<link rel="stylesheet" href="atlas-kit:1.css"></head><body>
"""
TAIL = """<script src="atlas-kit:1.js"></script></body></html>"""
MANIFEST = {"kit": 1, "id": "demo", "title": "Demo", "questions": ["how does it flow?"],
            "summary": "A card with a scene.", "anchors": ["demo.py"], "language": "en"}
SCENE = '<ex-scene src="atlas-media:flow" source="illustrative" caption="a row through two stages"></ex-scene>'

YAML_SCENE = """
size: [640, 240]
nodes:
  - {id: row, kind: chip, text: A-1, sub: "empty", at: [20, 90], size: [110, 40]}
  - {id: clean, kind: box, text: clean, sub: "stage 0", at: [180, 80], size: [120, 60]}
  - {id: done, kind: box, text: done, at: [340, 80], size: [120, 60]}
  - {id: sum, kind: label, text: "3 rows", at: [520, 110]}
edges:
  - {from: clean, to: done, dashed: true}
steps:
  - title: "A row arrives"
    detail: "Its category is empty, so it cannot be routed yet."
    show: [row]
    focus: [row]
  - title: "clean fills it in"
    show: [clean]
    move: {row: [184, 90]}
    sub: {row: "shoes"}
  - title: "Done"
    show: [done, sum]
    tone: {done: ok}
    focus: []
"""


def card(tmp_path: Path, body: str = SCENE) -> Path:
    d = tmp_path / "demo"
    (d / "media").mkdir(parents=True)
    (d / "card.yaml").write_text(yaml.safe_dump(MANIFEST), "utf-8")
    (d / "index.html").write_text(HEAD + body + TAIL, "utf-8")
    return d


def scene_source(d: Path, text: str = YAML_SCENE, name: str = "flow") -> Path:
    p = d / "media" / "scenes" / f"{name}.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, "utf-8")
    return p


def test_bake_scene_writes_a_small_manifest(tmp_path):
    d = card(tmp_path)
    scene_source(d)
    written = bake_card(d)["media"]["flow"]
    assert written["kind"] == "scene" and written["steps"] == 3
    manifest = json.loads((d / "media" / "flow.json").read_text("utf-8"))
    assert manifest["kind"] == "scene" and manifest["id"] == "flow"
    assert manifest["scene"]["nodes"][0]["id"] == "row"
    assert manifest["sources"]["media/scenes/flow.yaml"]
    assert (d / "media" / "flow.json").stat().st_size < 8_000
    assert lint_card(d) == []


def test_scene_json_source_works_too(tmp_path):
    d = card(tmp_path)
    src = d / "media" / "scenes" / "flow.json"
    src.parent.mkdir(parents=True)
    src.write_text(json.dumps(yaml.safe_load(YAML_SCENE)), "utf-8")
    assert bake_card(d)["media"]["flow"]["steps"] == 3


def test_scene_needs_a_source(tmp_path):
    d = card(tmp_path)
    (d / "media" / "bake.yaml").write_text("scene:\n  flow: {}\n", "utf-8")
    with pytest.raises(BakeError, match="no scene source"):
        bake_card(d)


def test_scene_needs_two_steps(tmp_path):
    d = card(tmp_path)
    scene_source(d, YAML_SCENE.split("  - title: \"clean fills it in\"")[0] + "    sub: {row: shoes}\n")
    with pytest.raises(BakeError, match="2–12"):
        bake_card(d)


def test_every_step_needs_a_title(tmp_path):
    d = card(tmp_path)
    scene_source(d, YAML_SCENE.replace('  - title: "Done"', "  - title: \"\""))
    with pytest.raises(BakeError, match="needs a title"):
        bake_card(d)


def test_a_step_must_change_or_explain_something(tmp_path):
    d = card(tmp_path)
    scene_source(d, YAML_SCENE.replace('  - title: "Done"\n    show: [done, sum]\n    tone: {done: ok}\n    focus: []',
                                       '  - title: "Done"'))
    with pytest.raises(BakeError, match="pointless"):
        bake_card(d)


def test_scene_rejects_unknown_nodes_and_tones(tmp_path):
    d = card(tmp_path)
    scene_source(d, YAML_SCENE.replace("move: {row: [184, 90]}", "move: {ghost: [1, 2]}"))
    with pytest.raises(BakeError, match="unknown node"):
        bake_card(d)
    scene_source(d, YAML_SCENE.replace("tone: {done: ok}", "tone: {done: purple}"))
    with pytest.raises(BakeError, match="tone"):
        bake_card(d)


def test_scene_names_must_be_unique_per_kind(tmp_path):
    d = card(tmp_path, SCENE + '<ex-chart src="atlas-media:flow" source="illustrative" caption="c"></ex-chart>')
    scene_source(d)
    (d / "media" / "flow.vl.json").write_text(json.dumps({"data": {"values": [{"a": 1}]}, "mark": "bar"}), "utf-8")
    with pytest.raises(BakeError, match="declared as both"):
        bake_card(d)


def test_pack_carries_the_scene_as_data(tmp_path):
    d = card(tmp_path)
    scene_source(d)
    bake_card(d)
    pack_card(d, tmp_path / "out")
    html = (tmp_path / "out" / "index.html").read_text("utf-8")
    assert 'id="atlas-media-registry"' in html and '"kind":"scene"' in html
    assert "data:image/" not in html.split('id="atlas-media-registry"')[1].split("</script>")[0]
    assert len(html) < 105_000          # the inlined kit dominates a one-page card


def test_packed_kit_keeps_scene_input_and_bar_label_guards(tmp_path):
    """The inlined kit is what readers run: keep the fixes that shipped with it in the pack."""
    d = card(tmp_path)
    scene_source(d)
    bake_card(d)
    pack_card(d, tmp_path / "out")
    html = (tmp_path / "out" / "index.html").read_text("utf-8")
    # Enter/Space on the Prev/dot buttons must activate them, and the cinema owns navigation while screening.
    assert 'e.target.closest("button, a, input, select")' in html
    assert "if (!inCinema()) show(current + 1)" in html
    # Bar text is painted twice: over the track and, clipped to the fill, over the fill.
    assert ".ex-node.k-bar .ex-label" in html and ".ex-node.k-bar .ex-label.ex-on-fill" in html


def test_packed_kit_relabels_runtime_text_and_skips_idle_anim_frames(tmp_path):
    """The kit builds scene/anim/cinema labels after load: a host language switch must reach all of them, and a
    playing animation must only redraw when its sprite frame changes."""
    d = card(tmp_path)
    scene_source(d)
    bake_card(d)
    pack_card(d, tmp_path / "out")
    html = (tmp_path / "out" / "index.html").read_text("utf-8")
    # ex-scene joins the badge relabel, and its Next button and fallback hint are rebuilt from t().
    assert 'querySelectorAll("ex-table, ex-chart, ex-anim, ex-scene")' in html
    assert "node.__scene.relabel()" in html
    assert 'next.textContent = t("next")' in html
    # The screening launch button and the anim scrubber label follow the language too.
    assert 'querySelector(".ex-cinema-launch")' in html
    assert 'scrub.getAttribute("aria-label")' in html
    # Multi-subtag BCP 47 tags such as zh-Hans-CN are accepted.
    assert "(-[a-z0-9]{2,8})*$" in html
    # draw() runs on resize and language switches; tick() only asks for it when the frame index changed.
    assert "if (frame !== before) draw();" in html


def test_packed_kit_forwards_escape_outside_cinema(tmp_path):
    """Key events inside the sandboxed card never reach the viewer, so the kit posts the close message itself."""
    d = card(tmp_path)
    scene_source(d)
    bake_card(d)
    pack_card(d, tmp_path / "out")
    html = (tmp_path / "out" / "index.html").read_text("utf-8")
    assert 'post({ type: "atlas:close" })' in html
    assert '!document.body.classList.contains("ex-cinema-on")' in html


def test_lint_rejects_an_unbaked_scene(tmp_path):
    d = card(tmp_path)
    assert any("not baked" in p for p in lint_card(d))


def test_a_tampered_manifest_is_rejected(tmp_path):
    d = card(tmp_path)
    scene_source(d)
    bake_card(d)
    manifest = json.loads((d / "media" / "flow.json").read_text("utf-8"))
    manifest["scene"]["steps"][0]["title"] = ""
    (d / "media" / "flow.json").write_text(json.dumps(manifest), "utf-8")
    assert any("needs a title" in p for p in lint_card(d))


def test_scene_grows_a_cell_and_moves_a_chip():
    scene = normalize_scene({
        "nodes": [{"id": "cell", "kind": "box", "at": [10, 10], "size": [40, 40], "dashed": True},
                  {"id": "chip", "kind": "chip", "at": [0, 0]}],
        "edges": [{"from": "chip", "to": [200, 40]}],
        "steps": [{"title": "one", "detail": "start"},
                  {"title": "two", "size": {"cell": [80, 80]}, "move": {"chip": [30, 30]}}],
    })
    assert validate_scene(scene) == []
    assert scene["nodes"][0]["dashed"] is True
    assert scene["edges"][0]["to"] == [200, 40]


def test_scene_rejects_a_bad_size_or_point():
    scene = normalize_scene({
        "nodes": [{"id": "cell", "kind": "box", "at": [10, 10]}],
        "edges": [{"from": "cell", "to": "nowhere"}],
        "steps": [{"title": "one", "detail": "start"},
                  {"title": "two", "size": {"cell": [0, 40]}}],
    })
    errors = validate_scene(scene)
    assert any("size[cell] must be positive" in e for e in errors)
    assert any("must name a node id or be a point" in e for e in errors)


def test_validate_scene_accepts_defaults():
    scene = normalize_scene({"nodes": [{"id": "a", "text": "x"}],
                             "steps": [{"title": "one", "detail": "why"}, {"title": "two", "show": ["a"]}]})
    assert scene["size"] == [720, 300]
    assert scene["nodes"][0]["kind"] == "box"
    assert validate_scene(scene) == []


def test_validate_scene_reports_several_problems_at_once():
    scene = normalize_scene({"nodes": [{"id": "1bad", "kind": "blob", "at": [9000, 0], "tone": "loud"}],
                             "steps": [{"title": "x", "show": ["nope"]}, {"title": "y", "detail": "z"}]})
    errors = validate_scene(scene)
    assert len(errors) >= 4 and any("id must start" in e for e in errors)


def test_cli_bake_only_scene(tmp_path, capsys):
    d = card(tmp_path)
    scene_source(d)
    assert main(["bake", str(d), "--only", "flow"]) == 0
    assert json.loads(capsys.readouterr().out)["cards"]["demo"]["media"]["flow"]["kind"] == "scene"


def test_auto_layout_flow_compare_layers_grid_and_symbolic_moves():
    for mode, nodes in [
        ("flow", [{"id": "tok", "kind": "chip", "text": "样本"}, {"id": "s1", "text": "清洗"}, {"id": "s2", "text": "索引"}]),
        ("compare", [{"id": "a1", "lane": "naive", "text": "全量 Softmax", "sub": "72万类 OOM"},
                     {"id": "b1", "lane": "design", "text": "Present Codebook", "sub": "只算当前批"}]),
        ("layers", [{"id": "top", "row": 0, "text": "入口层"}, {"id": "mid1", "row": 1, "text": "核心调度"},
                    {"id": "mid2", "row": 1, "text": "工具注册"}, {"id": "bot", "row": 2, "text": "模型适配"}]),
        ("grid", [{"id": "c00", "row": 0, "col": 0, "text": "A"}, {"id": "c01", "row": 0, "col": 1, "text": "B"},
                  {"id": "c10", "row": 1, "col": 0, "text": "C"}]),
    ]:
        scene = normalize_scene({
            "layout": mode,
            "nodes": nodes,
            "steps": [
                {"title": "第一步", "detail": "痛点是什么", "show": [nodes[0]["id"]]},
                {"title": "第二步", "detail": "核心解法", "show": [nodes[-1]["id"]],
                 "move": {nodes[0]["id"]: f"@{nodes[-1]['id']}:above"}},
            ],
        })
        assert validate_scene(scene) == [], (mode, validate_scene(scene))
        # No two non-label nodes should overlap in initial layout.
        boxes = [(n["at"][0], n["at"][1], n["at"][0] + n["size"][0], n["at"][1] + n["size"][1])
                 for n in scene["nodes"] if n["kind"] != "label"]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                ax0, ay0, ax1, ay1 = boxes[i]
                bx0, by0, bx1, by1 = boxes[j]
                assert ax1 <= bx0 or bx1 <= ax0 or ay1 <= by0 or by1 <= ay0, (mode, boxes[i], boxes[j])
        # Symbolic move resolved to numeric [x, y].
        moved = scene["steps"][1]["move"][nodes[0]["id"]]
        assert isinstance(moved, list) and len(moved) == 2 and all(isinstance(v, (int, float)) for v in moved)


def test_card_schema_accepts_design_metadata(tmp_path):
    d = card(tmp_path)
    scene_source(d)
    bake_card(d)
    manifest = {
        **MANIFEST,
        "kind": "drilldown",
        "context": {
            "role": "核心调度 · 状态管理",
            "problem": "直接传全量历史会导致上下文溢出",
            "tradeoff": "按轮次裁剪并保留工具契约，代价是失去超早期细节",
        },
    }
    (d / "card.yaml").write_text(yaml.safe_dump(manifest, allow_unicode=True), "utf-8")
    assert lint_card(d) == []


def test_live_record_list_patch_append_and_split_layout():
    scene = normalize_scene({
        "layout": "split",
        "nodes": [
            {"id": "stk", "side": "left", "kind": "list", "text": "朴素递归栈", "tone": "del",
             "items": ["Frame 1: Triage.run()"]},
            {"id": "st", "side": "right", "kind": "record", "text": "Runner 唯一状态", "sub": "1 份", "tone": "ok",
             "rows": ["agent: Triage", "turns: 1 / 10"]},
            {"id": "q", "side": "right", "kind": "list", "text": "消息清单 items",
             "items": ["[0] User: 退订单 #1024"]},
        ],
        "steps": [
            {"title": "1. 朴素写法压栈分裂", "detail": "嵌套调用长出两份上下文。",
             "show": ["stk"], "append": {"stk": [{"v": "Frame 2: Refund.run() [独立预算!]", "tone": "del"}]}},
            {"title": "2. 原地换指针不压栈", "detail": "只改 current_agent 字段，清单继续追加。",
             "show": ["st", "q"],
             "patch": {"st": {"agent": {"v": "Refund", "tone": "ok"}, "turns": "2 / 10"}},
             "append": {"q": "[1] Call: transfer_to_refund(#1024)"}},
        ],
    })
    assert validate_scene(scene) == []
    # Compact aspect ratio (never an ultra-wide 1135x248 strip).
    assert scene["size"][0] <= 860 and scene["size"][1] >= 260
    # Height pre-sized for the appended 2nd row.
    st_node = next(n for n in scene["nodes"] if n["id"] == "st")
    q_node = next(n for n in scene["nodes"] if n["id"] == "q")
    assert st_node["size"][1] >= 32 + 2 * 26 + 8
    assert q_node["size"][1] >= 32 + 2 * 26 + 8
    # Step 2 compiled patched record rows and appended list rows.
    assert scene["steps"][1]["rows"]["st"][0]["k"] == "agent"
    assert scene["steps"][1]["rows"]["st"][0]["v"] == "Refund"
    assert scene["steps"][1]["rows"]["st"][0]["tone"] == "ok"
    assert len(scene["steps"][1]["rows"]["q"]) == 2


def test_long_row_auto_wraps_and_bidirectional_edges_curve_apart():
    scene = normalize_scene({
        "layout": "split",
        "nodes": [
            {"id": "a", "side": "left", "kind": "record", "text": "调度器", "sub": "next_request()",
             "rows": ["spider_is_idle: scraper.slot.is_idle() and inprogress and active and has_pending_requests()"]},
            {"id": "b", "side": "right", "kind": "record", "text": "引擎 _Slot", "sub": "inprogress",
             "rows": ["status: running"]},
        ],
        "edges": [
            {"from": "a", "to": "b", "label": "取请求"},
            {"from": "b", "to": "a", "label": "空闲关闭"},
        ],
        "steps": [
            {"title": "1. 取请求", "detail": "双向边分开弯折。", "focus": ["a", "b"], "badge": {"a": "✓ 放行"}},
            {"title": "2. 停机", "detail": "关闭。", "focus": ["b"], "badge": {"b": "⏸ 背压暂停"}},
        ],
    })
    assert validate_scene(scene) == []
    # Long k+v row automatically stacks and wraps into multiple lines.
    row0 = scene["nodes"][0]["rows"][0]
    assert row0["stacked"] is True and len(row0["lines"]) >= 2
    # Bidirectional edges both receive curve bend offsets.
    assert scene["edges"][0].get("bend", 0) != 0 and scene["edges"][1].get("bend", 0) != 0
    # Dynamic status badges normalized cleanly.
    assert scene["steps"][0]["badge"]["a"] == {"text": "✓ 放行", "tone": "ok"}
    assert scene["steps"][1]["badge"]["b"] == {"text": "⏸ 背压暂停", "tone": "warn"}


def test_lint_scene_hygiene_allows_natural_code_names_and_catches_stiff_or_raw_exprs(tmp_path):
    d = card(tmp_path)
    manifest = yaml.safe_load((d / "card.yaml").read_text("utf-8"))
    manifest["kind"] = "decision"
    (d / "card.yaml").write_text(yaml.safe_dump(manifest, allow_unicode=True), "utf-8")
    scene_source(d, text=yaml.safe_dump({
        "layout": "split",
        "nodes": [
            {"id": "a", "side": "left", "kind": "record", "text": "节点 A", "rows": ["k: v"]},
            {"id": "b", "side": "right", "kind": "record", "text": "节点 B", "rows": ["k: v"]},
        ],
        "edges": [],
        "steps": [
            {"title": "1. 步一", "detail": "甲负责拉取任务；乙负责算哈希去重；丙负责落盘归档。"},
            {"title": "2. 步二", "detail": "这里直接背诵 not running or not _slot and len(self.active) >= 16 表达式。"},
        ],
    }, allow_unicode=True))
    bake_card(d)
    errs = lint_card(d)
    joined = "\n".join(errs)
    assert "no edges" in joined
    assert "expected 4–12" in joined
    assert "multiple semicolons" in joined
    assert "raw code expression" in joined

    # Natural spoken narration that names real symbols (`Agent.as_tool()`, `max_turns=10`, `_slot`) passes cleanly.
    scene_source(d, text=yaml.safe_dump({
        "layout": "split",
        "nodes": [
            {"id": "a", "side": "left", "kind": "record", "text": "节点 A", "rows": ["k: v"]},
            {"id": "b", "side": "right", "kind": "record", "text": "节点 B", "rows": ["k: v"]},
        ],
        "edges": [{"from": "a", "to": "b", "label": "流转"}],
        "steps": [
            {"title": f"{i}. 步骤", "detail": "你看左边这个节点，调 `Agent.as_tool()` 或设 `max_turns=10`、检查 `_slot` 时都很自然。",
             "focus": ["a", "b"], "active_edges": [["a", "b"]]}
            for i in range(1, 5)
        ],
    }, allow_unicode=True))
    bake_card(d)
    assert lint_card(d) == []

    # Integer active_edges indices or edges disjoint from focus are caught deterministically.
    scene_source(d, text=yaml.safe_dump({
        "layout": "flow",
        "nodes": [
            {"id": "a", "kind": "box", "text": "A"},
            {"id": "b", "kind": "box", "text": "B"},
            {"id": "c", "kind": "box", "text": "C"},
            {"id": "d", "kind": "box", "text": "D"},
        ],
        "edges": [{"from": "a", "to": "b"}, {"from": "c", "to": "d"}],
        "steps": [
            {"title": "1", "detail": "你看左边 A 到 B。", "focus": ["a", "b"], "active_edges": [0]},
            {"title": "2", "detail": "你看右边 C 到 D。", "focus": ["c", "d"], "active_edges": [["a", "b"]]},
            {"title": "3", "detail": "继续看 C 到 D。", "focus": ["c", "d"], "active_edges": [["b", "c"]]},
            {"title": "4", "detail": "收尾。", "focus": ["c", "d"], "active_edges": []},
        ],
    }, allow_unicode=True))
    bake_card(d)
    ae_errs = "\n".join(lint_card(d))
    assert "integer index `0`" in ae_errs
    assert "does not touch any focused node" in ae_errs
    assert "does not match any `{from, to}` edge" in ae_errs


def test_browser_geometry_audit_catches_real_overlap_and_passes_clean_scene(tmp_path):
    from atlas_explainer.pack import audit_card_browser

    # 1. Clean auto-layout scene passes Chrome audit.
    clean_dir = card(tmp_path / "clean")
    scene_source(clean_dir, text=yaml.safe_dump({
        "layout": "split",
        "nodes": [
            {"id": "a", "side": "left", "kind": "record", "text": "请求对象", "rows": ["url: /page/1"]},
            {"id": "b", "side": "right", "kind": "record", "text": "调度队列", "rows": ["size: 1"]},
        ],
        "edges": [{"from": "a", "to": "b", "label": "去重入队"}],
        "steps": [
            {"title": "1. 入队前", "detail": "先构造请求对象。", "focus": ["a"]},
            {"title": "2. 入队后", "detail": "去重后写入调度队列。", "focus": ["a", "b"]},
        ],
    }, allow_unicode=True))
    bake_card(clean_dir)
    errs, warns = audit_card_browser(clean_dir)
    if warns and any("skipped" in w for w in warns):
        pytest.skip("Chrome/Node not available")
    assert errs == []

    # 2. Intentionally overlapping manual-coordinate nodes MUST be caught.
    bad_dir = card(tmp_path / "bad")
    scene_source(bad_dir, text=yaml.safe_dump({
        "size": [600, 300],
        "nodes": [
            {"id": "a", "kind": "box", "at": [40, 40], "size": [200, 80], "text": "节点甲"},
            {"id": "b", "kind": "box", "at": [100, 60], "size": [200, 80], "text": "节点乙"},
        ],
        "steps": [
            {"title": "1. 重叠", "detail": "两个节点故意叠在一起。"},
            {"title": "2. 继续", "detail": "依然叠在一起。"},
        ],
    }, allow_unicode=True))
    bake_card(bad_dir)
    errs, _ = audit_card_browser(bad_dir)
    assert any("overlap" in e for e in errs), f"expected overlap error, got: {errs}"


def test_step_code_spotlight_normalizes_and_validates(tmp_path):
    scene = normalize_scene({
        "layout": "flow",
        "nodes": [
            {"id": "a", "kind": "box", "text": "入口"},
            {"id": "b", "kind": "box", "text": "引擎"},
        ],
        "edges": [{"from": "a", "to": "b", "label": "调度"}],
        "steps": [
            {
                "title": "1. 入口启动",
                "detail": "你看左边入口启动引擎。",
                "focus": ["a"],
                "code": {"target": "atlas://src/run.py#Runner.run:42-68", "note": "这里启动主循环。"},
            },
            {
                "title": "2. 背压判断",
                "detail": "你看右边引擎检查队列容量。",
                "focus": ["a", "b"],
                "active_edges": [["a", "b"]],
                "code": {"file": "src/engine.py", "lines": [[10, 20], [55, 62]], "why": "两段关键刹车逻辑。"},
            },
        ],
    })
    assert validate_scene(scene) == []
    assert scene["steps"][0]["code"] == {
        "target": "src/run.py#Runner.run",
        "ranges": [[42, 68]],
        "note": "这里启动主循环。",
    }
    assert scene["steps"][1]["code"] == {
        "target": "src/engine.py",
        "ranges": [[10, 20], [55, 62]],
        "note": "两段关键刹车逻辑。",
    }
