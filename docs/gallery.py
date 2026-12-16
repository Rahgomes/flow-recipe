#!/usr/bin/env python3
"""Rebuilds every image of the README: python3 docs/gallery.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "examples" / "custom")]
from banner import banner  # noqa: E402
from flow_recipe.build import build  # noqa: E402
from flow_recipe.engine import Scene  # noqa: E402
from flow_recipe.objects import draw, names  # noqa: E402
from flow_recipe.themes import PRESETS, palette  # noqa: E402

OUT = ROOT / "docs" / "images"


def objects(mode):
    c, cols, cell = palette("violet", mode), 10, 82.4
    rows = -(-len(names()) // cols)
    s = Scene(880, 40 + rows * 96, 8.0, c, f"objects/{mode}")
    s.title, s.desc = "Drawn objects", "The drawn objects of Flow Recipe: " + ", ".join(names())
    for i, name in enumerate(names()):
        x, y = 28 + (i % cols) * cell, 22 + (i // cols) * 96
        s.card(x + 4, y, cell - 8, 88, r=12)
        s.add(draw(name, c, x + cell / 2, y + 36, .8))
        s.box(x + 6, y + 66, cell - 12, 18, name, 11.5, 500, c["sub"], "middle", minimum=10.5)
    return s.svg()


def themes(mode):
    s = Scene(880, 150, 8.0, palette("mono", mode), f"themes/{mode}")
    s.title, s.desc = "Theme presets", "Presets: " + ", ".join(PRESETS)
    for i, name in enumerate(PRESETS):
        c, x = palette(name, mode), 28 + i * 138.8
        s.rect(x, 24, 130, 102, c["bg"], c["line"], 14)
        s.rect(x + 10, 34, 110, 48, c["panel"], c["line"], 10)
        s.add(draw("server", c, x + 36, 58, .6) + draw("robot", c, x + 92, 58, .6))
        s.box(x + 10, 88, 110, 30, name, 14, 700, c["accent"], "middle")
    return s.svg()


if __name__ == "__main__":
    for mode in ("dark", "light"):
        for name, make in (("banner", banner), ("objects", objects), ("themes", themes)):
            (OUT / f"{name}-{mode}.svg").write_text(make(mode), encoding="utf-8")
    for path in sorted((ROOT / "examples").glob("*.json")):
        build(path, OUT)
    print(len(list(OUT.glob("*.svg"))), "files in", OUT)
