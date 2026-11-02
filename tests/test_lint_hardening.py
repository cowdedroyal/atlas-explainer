"""Defence in depth for lint: the scanner must see, or reject, what a browser would execute."""

from __future__ import annotations

import io
import json
import shutil
import sys
import time
from pathlib import Path

import pytest

from atlas_explainer.cli import main
from atlas_explainer.pack import MAX_BYTES, lint_card

EXAMPLES = Path(__file__).parent.parent / "examples"
GOOD = EXAMPLES / "order-cleaning-pipeline"


@pytest.fixture
def card(tmp_path) -> Path:
    dst = tmp_path / GOOD.name
    shutil.copytree(GOOD, dst)
    return dst


def edit(card: Path, old: str, new: str, file: str = "index.html"):
    p = card / file
    text = p.read_text("utf-8")
    assert old in text, old
    p.write_text(text.replace(old, new, 1), "utf-8")


def problems_with(card: Path, text: str, needle: str):
    edit(card, "<p>每行是一笔订单", text + "<p>每行是一笔订单")
    problems = lint_card(card)
    assert any(needle in p for p in problems), problems
    return problems


# ---- duplicate attributes (ae-pack#2, x-security#5) ---------------------------------------------

@pytest.mark.parametrize("markup", [
    '<meta http-equiv="refresh" http-equiv="">',
    '<a href="https://x.test/" href="#ok">x</a>',
    '<img src="https://x.test/a.png" src="data:image/png;base64,AAAA">',
    '<img srcset="https://x.test/a.png 1x" srcset="data:image/png;base64,AAAA 1x">',
    '<svg><a xlink:href="javascript:alert(1)" xlink:href="#ok"><text>x</text></a></svg>',
])
def test_duplicate_attribute_is_an_error(card, markup):
    problems_with(card, markup, "repeats the attribute")


# ---- CDATA and foreign rawtext (ae-pack#0, ae-pack#1, x-security#1) -----------------------------

def test_cdata_section_is_rejected(card):
    problems_with(card, "<![CDATA[ x > <script>document.title='pwned'</script>]]>", "CDATA sections are not allowed")


def test_cdata_markup_is_still_scanned(card):
    problems = problems_with(card, "<![CDATA[ x > <script>document.title='pwned'</script>]]>", "CDATA")
    assert any("custom scripts" in p for p in problems), problems


@pytest.mark.parametrize("markup,needle", [
    ('<svg><title><img src="data:image/png;base64,AAAA" onerror="x"></title></svg>', "event handler"),
    ('<svg><style><img src="data:image/png;base64,AAAA" onerror="x"></style></svg>', "event handler"),
    ('<svg><xmp><script>document.title="x"</script></xmp></svg>', "inside <svg> or <math>"),
    ('<svg><noembed><script>document.title="x"</script></noembed></svg>', "inside <svg> or <math>"),
    ('<math><annotation-xml><img src="data:image/png;base64,AAAA" onerror="x"></annotation-xml></math>',
     "event handler"),
])
def test_markup_hidden_by_foreign_rawtext_is_rejected(card, markup, needle):
    problems_with(card, markup, needle)


def test_kit_script_inside_svg_is_rejected(card):
    # SVGScriptElement ignores `src` and executes the body, so the placeholder is not safe there.
    problems_with(card, '<svg><script src="atlas-kit:1.js">document.title="x"</script></svg>',
                  "inside <svg> or <math>")


def test_legitimate_inline_svg_drawing_still_lints_clean(card):
    svg = ('<svg viewBox="0 0 20 20" role="img"><title>A box</title><style>.a{fill:#2a6f97}</style>'
           '<rect class="a" width="20" height="20"/><use href="#mark"/></svg>')
    edit(card, "<p>每行是一笔订单", svg + "<p>每行是一笔订单")
    assert lint_card(card) == []


# ---- SMIL (ae-pack#3) ----------------------------------------------------------------------------

@pytest.mark.parametrize("markup", [
    '<svg><a><animate attributeName="href" values="javascript:alert(1)"/></a></svg>',
    '<svg><a><animate attributeName="xlink:href" to="javascript:alert(1)"/></a></svg>',
    '<svg><a><set attributeName="href" to="javascript:alert(1)"/></a></svg>',
    '<svg><set attributeName="fill" to="red"/></svg>',
])
def test_smil_that_can_hide_a_url_is_rejected(card, markup):
    problems_with(card, markup, "SMIL can retarget a URL attribute")


# ---- placeholder spelling (ae-pack#5) ------------------------------------------------------------

SCRIPT_TAG = '<script src="atlas-kit:1.js"></script>'


@pytest.mark.parametrize("script", [
    '<script src="atlas&#45;kit:1.js"></script>',
    '<script src="atlas-kit:1.js"></script >',
    '<script src="atlas-kit:1.js"/>',
    '<script src="atlas-kit:1.js" type="text/javascript"></script>',
    '<SCRIPT src="atlas-kit:1.js"></SCRIPT>',
    '<script src="atlas-kit:1.js">document.title="x"</script>',
    '<script src="https://x.test/a.js"></script>',
])
def test_non_canonical_or_external_script_fails_lint(card, script):
    edit(card, SCRIPT_TAG, script)
    assert lint_card(card)


@pytest.mark.parametrize("link", [  # quoting is free (see test_pack); order and extra attributes are not
    '<link href="atlas-kit:1.css" rel="stylesheet">',
    '<link rel="stylesheet" href="atlas-kit:1.css" media="screen">',
])
def test_non_canonical_stylesheet_placeholder_fails_lint(card, link):
    edit(card, '<link rel="stylesheet" href="atlas-kit:1.css">', link)
    assert lint_card(card)


def test_duplicate_external_src_next_to_the_placeholder_fails_lint(card):
    edit(card, SCRIPT_TAG, '<script src="https://x.test/a.js" src="atlas-kit:1.js"></script>')
    problems = lint_card(card)
    assert any("repeats the attribute" in p for p in problems), problems


def test_external_script_never_survives_a_clean_lint(card):
    edit(card, SCRIPT_TAG, SCRIPT_TAG + '<script src="https://x.test/a.js"></script>')
    assert any("custom scripts" in p for p in lint_card(card))


# ---- srcset (ae-pack#9) --------------------------------------------------------------------------

def test_srcset_candidates_are_checked_one_by_one(card):
    problems_with(card, '<img srcset="data:image/png;base64,AAAA 1x, https://x.test/a.png 2x">',
                  "points outside the card")


def test_all_inline_srcset_candidates_pass(card):
    edit(card, "<p>每行是一笔订单",
         '<img srcset="data:image/png;base64,AAAA 1x, data:image/png;base64,BBBB 2x"><p>每行是一笔订单')
    assert lint_card(card) == []


def test_srcset_does_not_hide_an_external_candidate_behind_a_comma_space(card):
    problems_with(card, '<img srcset="data:image/png;base64,AAAA, https://x.test/a.png">',
                  "points outside the card")


# ---- malformed input and cost (ae-pack#6, ae-pack#7, x-security#7) --------------------------------

def test_non_utf8_page_is_a_lint_error(card):
    (card / "index.html").write_bytes(b'<html>\xff\xfe<body></body></html>')
    problems = lint_card(card)
    assert any("not UTF-8" in p for p in problems), problems


def test_non_utf8_manifest_is_a_lint_error(card):
    (card / "card.yaml").write_bytes(b"id: \xff\xfe\n")
    problems = lint_card(card)
    assert any("not UTF-8" in p for p in problems), problems


def test_deeply_nested_manifest_is_a_lint_error(card):
    (card / "card.yaml").write_text("x: " + "[" * 5000 + "]" * 5000 + "\n", "utf-8")
    problems = lint_card(card)
    assert any("nested too deeply" in p or "not valid YAML" in p for p in problems), problems


def test_recursive_yaml_alias_is_a_lint_error(card):
    (card / "card.yaml").write_text("x: &x [*x]\n", "utf-8")
    assert lint_card(card)  # a YAMLError, converted to a problem


def test_deeply_nested_media_json_is_a_lint_error(card):
    edit(card, "<p>每行是一笔订单", '<ex-chart src="atlas-media:flow" source="illustrative" caption="x"></ex-chart>'
         "<p>每行是一笔订单")
    (card / "media").mkdir(exist_ok=True)
    (card / "media" / "flow.json").write_text("[" * 5000 + "]" * 5000, "utf-8")
    problems = lint_card(card)
    assert any("nested too deeply" in p for p in problems), problems


def test_two_hundred_kb_adversarial_card_is_rejected_fast(card):
    page = (card / "index.html").read_text("utf-8")
    (card / "index.html").write_text("<ex-flow>" * (200_000 // 9) + page, "utf-8")
    started = time.perf_counter()
    problems = lint_card(card)
    elapsed = time.perf_counter() - started
    assert any("limit" in p for p in problems), problems
    assert elapsed < 1.0, elapsed


def test_sub_limit_flow_scan_is_linear(card):
    page = (card / "index.html").read_text("utf-8")
    body = "<ex-flow>" * (100_000 // 9)     # under MAX_BYTES: exercises _structure_errors, not the size gate
    assert len(body) < MAX_BYTES
    (card / "index.html").write_text(body + page, "utf-8")
    started = time.perf_counter()
    lint_card(card)
    elapsed = time.perf_counter() - started
    assert elapsed < 1.0, elapsed


# ---- CLI output encoding (ae-pack#8) --------------------------------------------------------------

def test_cli_json_is_ascii_escaped_for_a_gbk_stdout(card, monkeypatch):
    edit(card, "<p>每行是一笔订单", '<a href="https://x.test/\U0001f600">x</a><p>每行是一笔订单')
    buf = io.BytesIO()
    stream = io.TextIOWrapper(buf, encoding="gbk", write_through=True)
    monkeypatch.setattr(sys, "stdout", stream)
    assert main(["lint", str(card)]) == 1
    stream.flush()
    report = json.loads(buf.getvalue().decode("ascii"))     # ASCII-only output: no GBK encode error
    assert report["ok"] is False
