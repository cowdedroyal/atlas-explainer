"""`atlas-explainer lint|bake|pack` — every command prints JSON, like `codeatlas`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .media import BakeError, bake_card, bake_names
from .pack import audit_card_browser, card_dirs, lint_card, pack_card


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="atlas-explainer", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("lint", help="check cards; exit 1 if any has problems")
    p.add_argument("path", nargs="+", type=Path, help="a card directory, or a directory containing card directories")
    p.add_argument("--no-browser", action="store_true", help="skip headless Chrome geometry audit")
    p = sub.add_parser("bake", help="render animation frames and Vega-Lite charts into media/ (needs the media extra)")
    p.add_argument("path", nargs="+", type=Path)
    p.add_argument("--only", action="append", metavar="NAME",
                   help="bake just this asset (repeatable); the default is every asset the card declares")
    p.add_argument("--allow-run", action="store_true",
                   help="run each card's media/bake.yaml `run` command (author-controlled shell code)")
    p = sub.add_parser("pack", help="lint, then write self-contained cards (kit, media and CSP inlined)")
    p.add_argument("path", nargs="+", type=Path)
    p.add_argument("-o", "--out", type=Path, required=True, help="output directory; one subdirectory per card, plus index.json")
    args = ap.parse_args(argv)

    dirs = [d for p in args.path for d in card_dirs(p)]
    if not dirs:
        print(json.dumps({"ok": False, "error": "no card.yaml found"}))
        return 1
    if args.cmd == "bake":
        return _bake(dirs, args.only, args.allow_run)
    if args.cmd == "lint":
        report, warnings = {}, {}
        for d in dirs:
            errs = lint_card(d)
            if not errs and not args.no_browser:
                berrs, bwarns = audit_card_browser(d)
                errs.extend(berrs)
                if bwarns:
                    warnings[d.name] = bwarns
            report[d.name] = errs
        ok = not any(report.values())
        payload = {"ok": ok, "cards": len(dirs), "problems": {k: v for k, v in report.items() if v}}
        if warnings:
            payload["warnings"] = warnings
        print(json.dumps(payload, indent=2))
        return 0 if ok else 1
    index, problems = [], {}
    for d in dirs:
        errs = lint_card(d)
        if errs:
            problems[d.name] = errs
            continue
        try:
            index.append(pack_card(d, args.out / d.name))
        except (ValueError, OSError) as e:
            problems[d.name] = [str(e)]
    if problems:
        print(json.dumps({"ok": False, "problems": problems}, indent=2))
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "packed": [c["id"] for c in index], "out": str(args.out)}))
    return 0


def _bake(dirs: list[Path], only: list[str] | None, allow_run: bool = False) -> int:
    """Bake each card; `--only` narrows the work so one slow render does not redo the rest."""
    ok, report = True, {}
    for d in dirs:
        try:
            result = bake_card(d, only=set(only) if only else None,
                               allow_run=True if allow_run else None)
        except BakeError as e:
            ok = False
            report[d.name] = {"ok": False, "error": str(e)}
            continue
        if only and not result["media"]:
            ok = False
            report[d.name] = {"ok": False, "error": f"nothing named {', '.join(only)}; this card declares "
                                                    f"{', '.join(bake_names(d)) or 'nothing'}"}
            continue
        report[d.name] = {"ok": True, "media": result["media"]}
    print(json.dumps({"ok": ok, "cards": report}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
