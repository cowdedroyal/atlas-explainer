"""Media: baking authored frames and Vega-Lite specs, and what lint/pack do with the result."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import yaml

from atlas_explainer.cli import main
from atlas_explainer.media import BakeError, bake_card, normalize_scene, validate_scene
from atlas_explainer.pack import lint_card, load_media, pack_card, pack_html

PIL = pytest.importorskip("PIL.Image", reason="the media extra draws the fixture frames")
vl_convert = pytest.importorskip("vl_convert", reason="the media extra compiles the fixture charts")

HEAD = """<!doctype html>
<html><head><meta charset="utf-8"><title>demo</title>
<link rel="stylesheet" href="atlas-kit:1.css"></head><body>
"""
TAIL = """<script src="atlas-kit:1.js"></script></body></html>"""

MANIFEST = {"kit": 1, "id": "demo", "title": "Demo", "questions": ["what is this?"],
            "summary": "A card with media.", "anchors": ["demo.py"], "language": "en"}

ANIM = '<ex-anim src="atlas-media:flow" source="illustrative" caption="a moving dot"></ex-anim>'
CHART = '<ex-chart src="atlas-media:sales" source="illustrative" caption="counts"></ex-chart>'


def card(tmp_path: Path, body: str = ANIM) -> Path:
    d = tmp_path / "demo"
    (d / "media").mkdir(parents=True)
    (d / "card.yaml").write_text(yaml.safe_dump(MANIFEST), "utf-8")
    (d / "index.html").write_text(HEAD + body + TAIL, "utf-8")
    return d


def frames(d: Path, name: str = "flow", n: int = 6) -> Path:
    out = d / "media" / "src" / name / "frames"
    out.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        im = PIL.new("RGBA", (120, 60), (0, 0, 0, 0))
        im.paste(PIL.new("RGBA", (20, 20), (42, 111, 151, 255)), (i * 14, 20))
        im.save(out / f"{i:03d}.png")
    return out


def spec(d: Path, name: str = "sales") -> Path:
    p = d / "media" / f"{name}.vl.json"
    p.write_text(json.dumps({
        "data": {"url": f"{name}.csv"},
        "mark": "bar",
        "encoding": {"x": {"field": "k", "type": "nominal"},
                     "y": {"field": "n", "type": "quantitative"},
                     "tooltip": [{"field": "k"}, {"field": "n"}]},
    }), "utf-8")
    (d / "media" / f"{name}.csv").write_text("k,n\na,3\nb,7\n", "utf-8")
    return p


# ---- baking an animation ---------------------------------------------------

def test_bake_anim_writes_sheet_and_manifest(tmp_path):
    d = card(tmp_path)
    frames(d)
    assert bake_card(d)["media"]["flow"]["frames"] == 6
    manifest = json.loads((d / "media" / "flow.json").read_text("utf-8"))
    assert manifest["kind"] == "anim" and manifest["id"] == "flow"
    assert manifest["frames"] == 6 and manifest["columns"] == 3     # 560px wide frames: two rows of three
    assert manifest["sheet"] == "flow.webp"
    assert (d / "media" / "flow.webp").is_file()
    assert manifest["sources"]["media/src/flow/frames/000.png"]
    assert lint_card(d) == []


def test_bake_honours_fps_width_and_captions(tmp_path):
    d = card(tmp_path)
    frames(d, n=4)
    (d / "media" / "bake.yaml").write_text(
        "anim:\n  flow:\n    frames: media/src/flow/frames/*.png\n    fps: 4\n    width: 60\n    captions: [one, two]\n",
        "utf-8")
    bake_card(d)
    m = json.loads((d / "media" / "flow.json").read_text("utf-8"))
    assert m["fps"] == 4 and m["ms"] == 250
    assert (m["width"], m["height"]) == (60, 30)
    assert m["captions"] == ["one", "two"]          # short lists are allowed; the rest falls back to the caption


def test_long_animations_are_subsampled(tmp_path, monkeypatch):
    import atlas_explainer.media as media

    monkeypatch.setattr(media, "MAX_FRAMES", 3)
    d = card(tmp_path)
    frames(d, n=9)
    bake_card(d)
    m = json.loads((d / "media" / "flow.json").read_text("utf-8"))
    assert m["frames"] == 3 and m["fps"] == 4      # 12 fps / 3


def test_bake_needs_frames(tmp_path):
    d = card(tmp_path)
    (d / "media" / "src" / "flow").mkdir(parents=True)
    (d / "media" / "bake.yaml").write_text("anim:\n  flow:\n    frames: media/src/flow/frames/*.png\n", "utf-8")
    with pytest.raises(BakeError, match="no frames match"):
        bake_card(d)


def test_bake_reports_a_failed_command(tmp_path):
    d = card(tmp_path)
    (d / "media" / "bake.yaml").write_text("anim:\n  flow:\n    run: exit 2\n    frames: media/src/flow/frames/*.png\n", "utf-8")
    with pytest.raises(BakeError, match="exit 2"):
        bake_card(d)


def test_bake_rejects_unknown_config(tmp_path):
    d = card(tmp_path)
    (d / "media" / "bake.yaml").write_text("animation:\n  flow: {}\n", "utf-8")
    with pytest.raises(BakeError, match="unknown key"):
        bake_card(d)


def test_bake_rejects_one_name_for_two_kinds(tmp_path):
    d = card(tmp_path, ANIM + CHART.replace("sales", "flow"))
    frames(d, name="flow")
    spec(d, name="flow")
    with pytest.raises(BakeError, match="both an animation and a chart"):
        bake_card(d)


def test_bake_from_a_video(tmp_path):
    iio = pytest.importorskip("imageio.v3")
    d = card(tmp_path, '<ex-anim src="atlas-media:clip" source="illustrative" caption="clip"></ex-anim>')
    src = d / "media" / "src" / "clip"
    src.mkdir(parents=True)
    stills = [PIL.new("RGB", (64, 32), (i * 20, 80, 120)) for i in range(4)]
    iio.imwrite(src / "clip.gif", stills, duration=200)
    (d / "media" / "bake.yaml").write_text(
        "anim:\n  clip:\n    video: media/src/clip/*.gif\n    fps: 5\n    width: 64\n", "utf-8")
    bake_card(d)
    m = json.loads((d / "media" / "clip.json").read_text("utf-8"))
    assert m["frames"] == 4 and m["fps"] == 5
    assert list(m["sources"])[0] == "media/src/clip/clip.gif"     # the video is the source, not its decoded stills
    assert lint_card(d) == []


# ---- lint sees what is missing, stale or mismatched -----------------------

def test_unbaked_media_is_a_lint_error(tmp_path):
    d = card(tmp_path)
    assert any("not baked" in p for p in lint_card(d))


def test_stale_media_is_rejected(tmp_path):
    d = card(tmp_path)
    frames(d)
    bake_card(d)
    assert lint_card(d) == []
    (d / "media" / "src" / "flow" / "frames" / "000.png").write_bytes(b"changed")
    problems = lint_card(d)
    assert any("stale" in p and "000.png" in p for p in problems), problems


def test_anim_and_chart_do_not_substitute_for_each_other(tmp_path):
    d = card(tmp_path, '<ex-chart src="atlas-media:flow" source="illustrative" caption="c"></ex-chart>')
    frames(d)                                        # bakes an `anim` called `flow`; the element wants a chart
    bake_card(d)
    assert any("needs a `chart` asset" in p for p in lint_card(d))


def test_media_needs_a_caption(tmp_path):
    d = card(tmp_path, '<ex-anim src="atlas-media:flow" source="illustrative"></ex-anim>')
    frames(d)
    bake_card(d)
    assert any("needs a caption" in p for p in lint_card(d))


def test_media_needs_a_name_and_a_source(tmp_path):
    d = card(tmp_path, '<ex-anim caption="x" source="illustrative"></ex-anim>')
    assert any('needs src="atlas-media:' in p for p in lint_card(d))


def test_media_name_is_a_slug(tmp_path):
    d = card(tmp_path, '<ex-anim src="atlas-media:../evil" caption="x" source="illustrative"></ex-anim>')
    assert any("letters, digits" in p for p in lint_card(d))


def test_media_size_is_budgeted(tmp_path, monkeypatch):
    import atlas_explainer.pack as pack

    d = card(tmp_path)
    frames(d)
    bake_card(d)
    monkeypatch.setattr(pack, "MAX_MEDIA_BYTES", 100)
    assert any("inlined media is" in p for p in lint_card(d))


def test_broken_manifest_is_reported(tmp_path):
    d = card(tmp_path)
    frames(d)
    bake_card(d)
    (d / "media" / "flow.json").write_text("{not json", "utf-8")
    assert any("not valid JSON" in p for p in lint_card(d))


# ---- packing: the page carries the media, nothing points outside ----------

def test_pack_inlines_the_sheet_and_the_registry(tmp_path):
    d = card(tmp_path)
    frames(d)
    bake_card(d)
    pack_card(d, tmp_path / "out")
    html = (tmp_path / "out" / "index.html").read_text("utf-8")
    assert 'id="atlas-media-registry"' in html
    assert "data:image/webp;base64," in html
    assert "atlas-media:flow" in html            # the element still names the entry; the kit resolves it
    assert "vega.min.js" not in html             # no runtime for a card that has no interactive chart


def test_pack_without_media_arguments_refuses_to_drop_pictures(tmp_path):
    d = card(tmp_path)
    frames(d)
    bake_card(d)
    with pytest.raises(ValueError, match="baked media"):
        pack_html((d / "index.html").read_text("utf-8"), MANIFEST)


# ---- charts ---------------------------------------------------------------

def test_bake_chart_writes_both_themes(tmp_path):
    d = card(tmp_path, CHART)
    spec(d)
    bake_card(d)
    m = json.loads((d / "media" / "sales.json").read_text("utf-8"))
    assert set(m["svg"]) == {"light", "dark"}
    assert m["svg"]["light"].startswith("<svg")
    assert m["vega"] is None                      # static unless bake.yaml asks for interaction
    assert m["tooltip"] == ["k", "n"]
    assert lint_card(d) == []


def test_chart_data_is_inlined(tmp_path):
    d = card(tmp_path, CHART)
    spec(d)
    bake_card(d)
    m = json.loads((d / "media" / "sales.json").read_text("utf-8"))
    assert "sales.csv" not in json.dumps(m["svg"])
    assert "a" in m["svg"]["light"]


def test_csv_cells_keep_the_text_they_were_written_with(tmp_path):
    d = card(tmp_path, CHART)
    spec(d)
    (d / "media" / "sales.csv").write_text("k,n\n1.1,3\n1.10,5\n007,2\nNan,4\nInfinity,1\n", "utf-8")
    bake_card(d)
    svg = json.loads((d / "media" / "sales.json").read_text("utf-8"))["svg"]["light"]
    for label in ("1.1", "1.10", "007", "Nan", "Infinity"):
        assert label in svg


def test_inlining_keeps_the_rest_of_the_data_object(tmp_path):
    d = card(tmp_path, CHART)
    (d / "media" / "sales.vl.json").write_text(json.dumps({
        "data": {"url": "items.json", "name": "orders", "format": {"type": "json", "property": "items"}},
        "mark": "bar",
        "encoding": {"x": {"field": "k", "type": "nominal"}, "y": {"field": "n", "type": "quantitative"}},
    }), "utf-8")
    (d / "media" / "items.json").write_text('{"items": [{"k": "alpha", "n": 3}, {"k": "beta", "n": 7}]}', "utf-8")
    (d / "media" / "bake.yaml").write_text("chart:\n  sales:\n    interactive: true\n", "utf-8")
    bake_card(d)
    m = json.loads((d / "media" / "sales.json").read_text("utf-8"))
    data = next(s for s in m["vega"]["light"]["data"] if "values" in s)
    assert data["name"] == "orders"
    assert data["format"] == {"type": "json", "property": "items"}
    assert "url" not in data
    assert "alpha" in m["svg"]["light"] and "beta" in m["svg"]["light"]


def test_interactive_chart_ships_the_runtime(tmp_path):
    d = card(tmp_path, '<ex-chart src="atlas-media:sales" source="illustrative" caption="c" interactive></ex-chart>')
    spec(d)
    (d / "media" / "bake.yaml").write_text("chart:\n  sales:\n    interactive: true\n", "utf-8")
    bake_card(d)
    m = json.loads((d / "media" / "sales.json").read_text("utf-8"))
    assert set(m["vega"]) == {"light", "dark"}
    pack_card(d, tmp_path / "out")
    html = (tmp_path / "out" / "index.html").read_text("utf-8")
    assert "vegaInterpreter" in html and "window.vega" in html
    assert "'unsafe-eval'" not in html           # interpreted expressions, not compiled ones


def test_chart_with_missing_data_file_fails(tmp_path):
    d = card(tmp_path, CHART)
    spec(d)
    (d / "media" / "sales.csv").unlink()
    with pytest.raises(BakeError, match="sales.csv"):
        bake_card(d)


def test_chart_with_remote_data_is_refused(tmp_path):
    d = card(tmp_path, CHART)
    (d / "media" / "sales.vl.json").write_text(json.dumps({"data": {"url": "https://example.test/a.csv"}, "mark": "bar"}),
                                              "utf-8")
    with pytest.raises(BakeError, match="remote"):
        bake_card(d)


def test_broken_spec_is_reported_with_the_spec_name(tmp_path):
    d = card(tmp_path, CHART)
    (d / "media" / "sales.vl.json").write_text(json.dumps({"mark": "nonsense"}), "utf-8")
    with pytest.raises(BakeError, match="sales.vl.json"):
        bake_card(d)


# ---- CLI ------------------------------------------------------------------

def test_cli_bake_only_narrows_the_work(tmp_path, capsys):
    d = card(tmp_path, ANIM + CHART)
    frames(d)
    spec(d)
    assert main(["bake", str(d), "--only", "flow"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert list(out["cards"]["demo"]["media"]) == ["flow"]
    assert not (d / "media" / "sales.json").exists()
    assert main(["bake", str(d)]) == 0
    assert (d / "media" / "sales.json").exists()


def test_cli_bake_reports_a_bad_card(tmp_path, capsys):
    d = card(tmp_path)
    assert main(["bake", str(d)]) == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False


def test_cli_pack_refuses_a_stale_card(tmp_path, capsys):
    d = card(tmp_path)
    frames(d)
    bake_card(d)
    (d / "media" / "src" / "flow" / "frames" / "000.png").write_bytes(b"changed")
    assert main(["pack", str(d), "-o", str(tmp_path / "out")]) == 1
    assert "stale" in capsys.readouterr().out


def test_load_media_ignores_specs(tmp_path):
    d = card(tmp_path, CHART)
    spec(d)
    bake_card(d)
    media, errors = load_media(d)
    assert errors == [] and list(media) == ["sales"]


def test_full_length_sheet_fits_webp_limits(tmp_path):
    from atlas_explainer.media import _sheet, SHEET_MAX_WIDTH, SHEET_MAX_HEIGHT, SHEET_MAX_PIXELS
    import io
    d = card(tmp_path)
    f = frames(d, n=1) / "000.png"
    w, h, columns, data = _sheet([f] * 240, 560)
    with PIL.open(io.BytesIO(data)) as image:
        assert image.width == w * columns <= SHEET_MAX_WIDTH
        assert image.height <= SHEET_MAX_HEIGHT
        assert image.width * image.height <= SHEET_MAX_PIXELS


@pytest.mark.parametrize("target", [None, 10])
def test_video_sampling_preserves_duration(tmp_path, target):
    iio = pytest.importorskip("imageio.v3")
    np = pytest.importorskip("numpy")
    d = card(tmp_path)
    video = d / "media/clip.mp4"
    iio.imwrite(video, [np.full((32, 64, 3), i * 7, dtype=np.uint8) for i in range(30)], fps=30)
    cfg = "anim:\n  flow:\n    video: media/clip.mp4\n    width: 64\n"
    if target:
        cfg += f"    fps: {target}\n"
    (d / "media/bake.yaml").write_text(cfg, "utf-8")
    bake_card(d)
    m = json.loads((d / "media/flow.json").read_text("utf-8"))
    assert m["frames"] == (target or 12)
    assert sum(m["durations"]) == pytest.approx(1000)
    assert m["frames"] * m["ms"] == pytest.approx(1000)


def test_video_frame_limit_preserves_duration(tmp_path):
    from atlas_explainer.media import _sample_video
    paths = [Path(str(i)) for i in range(300)]
    picked, durations = _sample_video(paths, [1000 / 30] * 300, 30)
    assert len(picked) == 240
    assert sum(durations) == pytest.approx(10000)


def test_json_data_bakes_lints_and_packs(tmp_path):
    d = card(tmp_path, CHART)
    p = spec(d)
    s = json.loads(p.read_text("utf-8"))
    s["data"]["url"] = "data.json"
    p.write_text(json.dumps(s), "utf-8")
    (d / "media/data.json").write_text('[{"k":"a","n":3}]', "utf-8")
    bake_card(d)
    assert lint_card(d) == []
    pack_card(d, tmp_path / "out")


def test_packed_interactive_chart_carries_bsd_notices(tmp_path):
    d = card(tmp_path, CHART)
    spec(d)
    (d / "media/bake.yaml").write_text("chart:\n  sales:\n    interactive: true\n", "utf-8")
    bake_card(d)
    pack_card(d, tmp_path / "out")
    html = (tmp_path / "out/index.html").read_text("utf-8")
    assert "University of Washington Interactive Data Lab" in html
    assert "Redistributions in binary form must reproduce" in html


def test_real_renderer_exports_bake_lint_and_pack(tmp_path):
    import shutil
    example = Path(__file__).parent.parent / "examples/renderer-imports"
    d = tmp_path / example.name
    shutil.copytree(example, d)
    result = bake_card(d)
    assert result["media"]["motion"]["frames"] == 13
    assert result["media"]["manim"]["frames"] == 10
    m = json.loads((d / "media/manim.json").read_text("utf-8"))
    assert sum(m["durations"]) == pytest.approx(1000)
    assert lint_card(d) == []
    pack_card(d, tmp_path / "out")
    assert "data:image/webp;base64," in (tmp_path / "out/index.html").read_text("utf-8")

# ---- authoring mistakes become BakeError, never a raw traceback ------------

def test_chart_data_outside_the_card_is_refused(tmp_path):
    d = card(tmp_path, CHART)
    p = spec(d)
    (tmp_path / "shared.csv").write_text("k,n\na,3\n", "utf-8")
    s = json.loads(p.read_text("utf-8"))
    s["data"]["url"] = "../../shared.csv"
    p.write_text(json.dumps(s), "utf-8")
    with pytest.raises(BakeError, match="inside the card"):
        bake_card(d)
    assert not (d / "media" / "sales.json").exists()


def test_frames_outside_the_card_leave_no_output(tmp_path):
    d = card(tmp_path)
    outside = tmp_path / "frames"
    outside.mkdir()
    PIL.new("RGBA", (8, 8)).save(outside / "000.png")
    (d / "media" / "bake.yaml").write_text("anim:\n  flow:\n    frames: ../frames/*.png\n", "utf-8")
    with pytest.raises(BakeError, match="outside the card"):
        bake_card(d)
    assert not (d / "media" / "flow.webp").exists()


def test_frames_pattern_must_be_relative(tmp_path):
    d = card(tmp_path)
    (d / "media" / "bake.yaml").write_text(
        f"anim:\n  flow:\n    frames: {tmp_path.as_posix()}/frames/*.png\n", "utf-8")
    with pytest.raises(BakeError, match="must be relative"):
        bake_card(d)


def test_chart_data_named_like_the_manifest_is_refused(tmp_path):
    d = card(tmp_path, CHART)
    p = spec(d)
    s = json.loads(p.read_text("utf-8"))
    s["data"]["url"] = "sales.json"
    p.write_text(json.dumps(s), "utf-8")
    data = d / "media" / "sales.json"
    data.write_text('[{"k": "a", "n": 3}]', "utf-8")
    with pytest.raises(BakeError, match="also the baked output"):
        bake_card(d)
    assert json.loads(data.read_text("utf-8")) == [{"k": "a", "n": 3}]


SCENE_BASE = {"size": [720, 300],
              "nodes": [{"id": "a", "kind": "box", "at": [10, 10]},
                        {"id": "b", "kind": "box", "at": [200, 10]}],
              "steps": [{"title": "one", "detail": "start"},
                        {"title": "two", "detail": "next"}]}


def test_scene_source_named_like_the_manifest_is_refused(tmp_path):
    d = card(tmp_path, '<ex-scene src="atlas-media:flow" source="illustrative" caption="c"></ex-scene>')
    (d / "media" / "flow.json").write_text(json.dumps(SCENE_BASE), "utf-8")
    (d / "media" / "bake.yaml").write_text("scene:\n  flow:\n    source: flow.json\n", "utf-8")
    with pytest.raises(BakeError, match="also the baked output"):
        bake_card(d)
    assert json.loads((d / "media" / "flow.json").read_text("utf-8")) == SCENE_BASE


def test_chart_data_url_built_at_bake_time_is_refused(tmp_path):
    d = card(tmp_path, CHART)
    (d / "media" / "sales.vl.json").write_text(json.dumps({
        "data": {"url": {"signal": "'https://example.test/x.csv'"}}, "mark": "bar"}), "utf-8")
    with pytest.raises(BakeError, match="built at bake time"):
        bake_card(d)


def test_chart_compiles_without_allowing_external_urls(tmp_path, monkeypatch):
    import vl_convert

    seen = {}
    real = vl_convert.vegalite_to_svg

    def capture(spec, **kwargs):
        seen.update(kwargs)
        return real(spec, **kwargs)

    monkeypatch.setattr(vl_convert, "vegalite_to_svg", capture)
    d = card(tmp_path, CHART)
    spec(d)
    bake_card(d)
    assert seen["allowed_base_urls"] == []


def test_geojson_crlf_is_normalized_when_hashing(tmp_path):
    from atlas_explainer.media import _hash

    lf, crlf = tmp_path / "a.geojson", tmp_path / "b.geojson"
    lf.write_bytes(b'{"type": "FeatureCollection"}\n')
    crlf.write_bytes(b'{"type": "FeatureCollection"}\r\n')
    assert _hash(lf) == _hash(crlf)


def test_json_data_with_a_bom_is_read(tmp_path):
    from codecs import BOM_UTF8

    d = card(tmp_path, CHART)
    p = spec(d)
    s = json.loads(p.read_text("utf-8"))
    s["data"]["url"] = "data.json"
    p.write_text(json.dumps(s), "utf-8")
    (d / "media" / "data.json").write_bytes(BOM_UTF8 + b'[{"k": "a", "n": 3}]')
    bake_card(d)
    assert "a" in json.loads((d / "media" / "sales.json").read_text("utf-8"))["svg"]["light"]


def test_invalid_json_data_is_a_bake_error(tmp_path):
    d = card(tmp_path, CHART)
    p = spec(d)
    s = json.loads(p.read_text("utf-8"))
    s["data"]["url"] = "data.json"
    p.write_text(json.dumps(s), "utf-8")
    (d / "media" / "data.json").write_text("[", "utf-8")
    with pytest.raises(BakeError, match="not valid JSON"):
        bake_card(d)


def test_non_utf8_csv_is_a_bake_error(tmp_path):
    d = card(tmp_path, CHART)
    spec(d)
    (d / "media" / "sales.csv").write_bytes("k,n\n名称,3\n".encode("gbk"))
    with pytest.raises(BakeError, match="not UTF-8"):
        bake_card(d)


def test_corrupt_frame_is_a_bake_error(tmp_path):
    d = card(tmp_path)
    (frames(d, n=1) / "000.png").write_bytes(b"not a png")
    with pytest.raises(BakeError, match="cannot read image"):
        bake_card(d)


@pytest.mark.parametrize("line,message", [
    ("fps: fast", "fps must be a number"),
    ("width: -5", "width must be a positive integer"),
    ("captions: nope", "captions must be a list"),
    ("video: 3", "video must be a glob pattern"),
])
def test_anim_settings_are_validated(tmp_path, line, message):
    d = card(tmp_path)
    frames(d)
    (d / "media" / "bake.yaml").write_text(f"anim:\n  flow:\n    {line}\n", "utf-8")
    with pytest.raises(BakeError, match=message):
        bake_card(d)


def test_non_utf8_bake_yaml_is_a_bake_error(tmp_path):
    d = card(tmp_path)
    (d / "media" / "bake.yaml").write_bytes("anim:\n  flow:\n    run: echo 测试\n".encode("gbk"))
    with pytest.raises(BakeError, match="not UTF-8"):
        bake_card(d)


def test_anim_entry_must_be_a_mapping(tmp_path):
    d = card(tmp_path)
    (d / "media" / "bake.yaml").write_text("anim:\n  flow: [1, 2]\n", "utf-8")
    with pytest.raises(BakeError, match="must map settings"):
        bake_card(d)


def _mutated(change):
    raw = copy.deepcopy(SCENE_BASE)
    change(raw)
    return raw


@pytest.mark.parametrize("change", [
    lambda s: s["nodes"][0].__setitem__("kind", ["box"]),
    lambda s: s["nodes"][0].__setitem__("tone", {"x": 1}),
    lambda s: s["steps"][1].__setitem__("show", [["a"]]),
    lambda s: s["steps"][1].__setitem__("focus", [{"a": 1}]),
    lambda s: s["steps"][1].__setitem__("tone", {"a": ["warn"]}),
    lambda s: s["steps"][1].__setitem__("detail", 7),
])
def test_validate_scene_reports_malformed_values_instead_of_crashing(change):
    errors = validate_scene(normalize_scene(_mutated(change)))
    assert isinstance(errors, list) and errors


def test_validate_scene_reports_a_raw_malformed_manifest():
    raw = _mutated(lambda s: s["steps"][1].__setitem__("show", [["a"]]))
    raw["nodes"][0]["kind"] = ["box"]
    assert validate_scene(raw)


def test_normalize_scene_handles_scalar_sections():
    assert validate_scene(normalize_scene({"nodes": 3, "edges": "x", "steps": {"a": 1}}))


def test_normalize_scene_allows_null_focus():
    raw = copy.deepcopy(SCENE_BASE)
    raw["steps"][1]["focus"] = None
    assert validate_scene(normalize_scene(raw)) == []
