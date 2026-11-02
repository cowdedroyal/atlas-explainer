"""The packed page's own envelope: the CSP comes before every author byte and allows only the scripts pack wrote.

Lint is the first line of defence; these tests cover the backstop that a card lint clean cannot move or drop.
"""

from __future__ import annotations

import base64
import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path

from atlas_explainer.pack import pack_card, pack_html

EXAMPLES = Path(__file__).parent.parent / "examples"


def sha(src: str) -> str:
    return "sha256-" + base64.b64encode(hashlib.sha256(src.encode("utf-8")).digest()).decode("ascii")


class Page(HTMLParser):
    """What the browser sees: real <meta> tags and inline script bodies, not raw substrings."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.metas: list[dict[str, str]] = []
        self.scripts: list[tuple[dict[str, str], str]] = []
        self._script = None

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            self.metas.append(dict(attrs))
        elif tag == "script":
            self._script = [dict(attrs), ""]

    def handle_data(self, data):
        if self._script is not None:
            self._script[1] += data

    def handle_endtag(self, tag):
        if tag == "script" and self._script is not None:
            self.scripts.append((self._script[0], self._script[1]))
            self._script = None


def parse(html: str) -> Page:
    page = Page()
    page.feed(html)
    return page


def policy(html: str) -> str:
    metas = [m for m in parse(html).metas if m.get("http-equiv", "").lower() == "content-security-policy"]
    assert len(metas) == 1, metas
    return metas[0]["content"]


def script_src(p: str) -> str:
    return p.split("script-src ", 1)[1].split(";", 1)[0]


def inline_scripts(html: str) -> list[str]:
    return [text for attrs, text in parse(html).scripts if attrs.get("type", "").lower() != "application/json"]


CARD = ('<!doctype html><html><head><link rel="stylesheet" href="atlas-kit:1.css"></head><body>'
        '<p>text</p><script src="atlas-kit:1.js"></script></body></html>')


def test_policy_precedes_every_author_byte_and_a_fake_head_cannot_move_it():
    # A lint-clean card can hide a <head> token in an attribute value; the browser would have parsed the old splice
    # inside that value and swallowed the policy.
    html = ('<div data-x="<head>"><img src="x" onerror="document.title=\'PWNED\'"></div>'
            '<link rel="stylesheet" href="atlas-kit:1.css">'
            '<script src="atlas-kit:1.js"></script>')
    out = pack_html(html, {}, media={})
    assert out.startswith('<!doctype html>\n<meta charset="utf-8">\n'
                          '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; ')
    assert out.index("Content-Security-Policy") < out.index("<div data-x=")
    assert policy(out).startswith("default-src 'none'; ")


def test_a_head_token_in_a_comment_does_not_drop_the_policy():
    html = "<!-- <head> -->\n" + CARD
    out = pack_html(html, {}, media={})
    assert out.index("Content-Security-Policy") < out.index("<!-- <head> -->")
    assert policy(out).startswith("default-src 'none'; ")


def test_authors_doctype_and_head_are_only_parse_errors():
    out = pack_html(CARD, {}, media={})
    assert out.count("<!doctype") == 2                    # ours first, the author's ignored by the parser
    assert out.index("Content-Security-Policy") < out.index("<!doctype html><html>")


def test_csp_allows_exactly_the_inline_script_pack_writes():
    out = pack_html(CARD, {}, media={})
    scripts = inline_scripts(out)
    assert len(scripts) == 1
    src = script_src(policy(out))
    assert src == "'" + sha(scripts[0]) + "'"
    assert "'unsafe-inline'" not in src and "'unsafe-eval'" not in src and "unsafe-hashes" not in src


def test_an_author_inline_script_is_never_allowlisted():
    body = 'document.title="PWNED"'
    out = pack_html(CARD + f"<script>{body}</script>", {}, media={})
    assert body in inline_scripts(out)
    assert "'" + sha(body) + "'" not in script_src(policy(out))


def test_chart_csp_allows_the_kit_and_the_vega_runtime(tmp_path):
    out = tmp_path / "out"
    pack_card(EXAMPLES / "data-interactions", out)
    html = (out / "index.html").read_text("utf-8")
    scripts = inline_scripts(html)
    assert len(scripts) == 2                              # vega runtime + kit, hashed separately
    assert set(re.findall(r"sha256-[A-Za-z0-9+/=]+", script_src(policy(html)))) == {sha(s) for s in scripts}


def test_csp_keeps_the_required_directives():
    p = policy(pack_html(CARD, {}, media={}))
    assert p.startswith("default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-")
    for directive in ("img-src data:", "font-src data:", "media-src data:",
                      "base-uri 'none'", "form-action 'none'"):
        assert directive in p


def test_manifest_language_fills_in_only_a_missing_author_lang():
    out = pack_html('<html lang="en"><body>x</body></html>', {"language": "zh"}, media={})
    assert "<html lang=\"en\">" in out and "<html lang=\"zh\">" not in out
    out = pack_html("<html><body>x</body></html>", {"language": "zh"}, media={})
    assert out.startswith('<!doctype html>\n<html lang="zh">\n<meta charset="utf-8">\n')
