"""build, check, review, export, doctor, objects, themes."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__
from .build import build, snippet
from .check import check
from .objects import names
from .themes import PRESETS

TOOLS = Path(__file__).resolve().parent.parent / "tools"


def node(script, args):
    if not shutil.which("node"):
        print("Needs Node.js. The SVG files are ready; only review and export use it.", file=sys.stderr)
        return 2
    return subprocess.call(["node", str(TOOLS / script), *map(str, args)])


def main(argv=None):
    p = argparse.ArgumentParser(prog="recipe.py", description="Scene JSON in, animated SVG out.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="render scenes to SVG and check them")
    b.add_argument("scenes", nargs="+")
    b.add_argument("--out", default="flow-recipe-out")
    b.add_argument("--theme", help="preset or #rrggbb, instead of the one in the scene")
    b.add_argument("--snippet", action="store_true", help="print the <picture> block")
    b.add_argument("--base", help="folder or URL of the images in the snippet, such as docs/images")
    c = sub.add_parser("check", help="check SVG files without a browser")
    c.add_argument("files", nargs="+")
    r = sub.add_parser("review", help="open SVG files in Chromium: overlaps, cut text, CPU, contact sheet")
    r.add_argument("files", nargs="+")
    r.add_argument("--sheet", default="contact-sheet.png", help="one image per format is written")
    r.add_argument("--cpu", action="store_true", help="also measure CPU (about 4s per file)")
    e = sub.add_parser("export", help="SVG to MP4, GIF or WebP, plus a poster")
    e.add_argument("file")
    e.add_argument("--format", choices=["mp4", "gif", "webp"], default="mp4")
    e.add_argument("--fps", default="20")
    e.add_argument("--width", default="0", help="output width in px (default: size of the SVG)")
    e.add_argument("--out")
    sub.add_parser("doctor", help="what is installed for review and export")
    sub.add_parser("objects", help="names of the drawn objects")
    sub.add_parser("themes", help="names of the theme presets")
    a = p.parse_args(argv)

    if a.cmd == "objects":
        print(" ".join(names()))
    elif a.cmd == "themes":
        print("\n".join(f"{k}: {v[0]} {v[1]}" for k, v in PRESETS.items()))
    elif a.cmd == "doctor":
        return node("doctor.mjs", [])
    elif a.cmd == "review":
        return node("review.mjs", a.files + ["--sheet", a.sheet] + (["--cpu"] if a.cpu else []))
    elif a.cmd == "export":
        return node("export.mjs", [a.file, "--format", a.format, "--fps", a.fps, "--width", a.width] + (["--out", a.out] if a.out else []))
    elif a.cmd == "check":
        return report(a.files)
    else:
        files, failed = [], False
        for path in a.scenes:
            try:
                spec, done = build(path, a.out, a.theme)
            except (ValueError, OSError, KeyError, TypeError, AttributeError) as err:
                print(f"ERROR {path}: {err}", file=sys.stderr)
                failed = True
                continue
            files += [d[0] for d in done]
            for target, scene, *_ in done:
                print(f"{target}  {scene.w}x{scene.h}  {scene.dur:.1f}s  {scene.animations} animations  {target.stat().st_size / 1024:.0f} KB")
            if a.snippet:
                for lang in dict.fromkeys(d[2] for d in done):
                    print(f"\n{snippet(done, lang, a.base)}\n")
        return 1 if report(files, quiet=True) or failed else 0
    return 0


def report(files, quiet=False):
    bad = 0
    for f in files:
        found = check(f)
        bad += sum(level == "error" for level, _ in found)
        for level, message in found:
            print(f"{level.upper()} {f}: {message}", file=sys.stderr)
        if not found and not quiet:
            print(f"ok {f}")
    return 1 if bad else 0
