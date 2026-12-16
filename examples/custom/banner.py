#!/usr/bin/env python3
"""A scene drawn by hand with the same parts the ready kinds use. It is the banner of the README.

python3 examples/custom/banner.py docs/images
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from flow_recipe.engine import Scene  # noqa: E402
from flow_recipe.objects import draw  # noqa: E402
from flow_recipe.themes import palette  # noqa: E402

CODE = [('"kind"', '"flow"'), ('"title"', '"Click Buy"'), ('"nodes"', "[ ... ]"), ('"steps"', "[ ... ]")]
OUT = [("browser", "README and site", "SVG, dark + light"), ("phone", "Phone", "redrawn, not shrunk"), ("play", "Slides and posts", "MP4, GIF, WebP")]


def banner(mode):
    c = palette({"accent": "#a78bfa", "accent2": "#38bdf8"}, mode)
    s = Scene(880, 340, 9.0, c, f"banner/{mode}")
    s.title = "Flow Recipe"
    s.desc = "Flow Recipe: a short scene file becomes an animated SVG for READMEs and sites, a phone version, and MP4 or GIF."
    s.text(34, 92, "Flow", 54, 800, extra=' letter-spacing="-1.5"')
    s.text(34, 148, "Recipe", 54, 800, c["accent"], extra=' letter-spacing="-1.5"')
    s.box(34, 170, 236, 66, "Animated explainers, made by your AI agent", 17, 500, c["sub"], valign="top")
    x = 34
    for label in ("SVG", "GIF", "MP4"):
        w = text = len(label) * 9 + 20
        s.pill(x + w / 2, 268, label, c["ink"])
        x += text + 8

    # The scene file.
    s.card(300, 56, 236, 228, c["accent"], 18)
    s.add(draw("document", c, 330, 88, .6))
    s.box(356, 74, 160, 28, "scene.json", 15, 700, mono=True)
    for i, (key, value) in enumerate(CODE):
        t, y = .5 + i * .55, 116 + i * 38
        with s.group(s.lit(t)):
            s.rect(314, y, 208, 31, c["panel2"], r=8)
            s.box(325, y, 72, 31, key, 12.5, 600, c["accent2"], mono=True)
            s.box(398, y, 118, 31, value, 12.5, 600, mono=True)

    # What comes out of it.
    for i, (obj, title, note) in enumerate(OUT):
        y, t = 44 + i * 88, 3.4 + i * 1.1
        line = [(536, 170), (566, 170), (566, y + 38), (596, y + 38)] if i != 1 else [(536, 170), (596, 170)]
        s.connector(line)
        s.trace(line, t - .7, t, c["accent"])
        s.packet(line, t - .7, t, c["accent"])
        s.rect(596, y, 250, 76, c["bg"], r=14)
        with s.group(s.lit(t)):
            s.card(596, y, 250, 76)
            s.add(draw(obj, c, 634, y + 38, .84, c["accent2"]))
            s.box(674, y + 13, 164, 24, title, 15, 700)
            s.box(674, y + 39, 164, 20, note, 12.5, 400, c["sub"])
        s.ping(596, y, 250, 76, [t])
    return s.svg()


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        (out / f"banner-{mode}.svg").write_text(banner(mode), encoding="utf-8")
        print(out / f"banner-{mode}.svg")
