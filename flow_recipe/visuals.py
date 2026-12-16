"""Small drawings that live inside a side of `compare` or a panel of `story`."""
import math

from .engine import SceneError, text_width
from .objects import draw

HEIGHTS = {"pipeline": 74, "terminal": 118, "track": 72}


def _type(spec):
    found = [k for k in HEIGHTS if k in spec]
    if len(found) != 1:
        raise SceneError(f"A visual has exactly one of: {', '.join(HEIGHTS)}. Got {sorted(spec)}.")
    return found[0]


def height(spec):
    kind = _type(spec)
    return HEIGHTS[kind] + (44 if kind == "pipeline" and spec.get("blocked") else 0)


def render(s, x, spec, a, b, w, t, color, paint):
    where, kind = s.where, _type(spec)
    s.where = f"{where}, {kind}"
    {"pipeline": _pipeline, "terminal": _terminal, "track": _track}[kind](s, x, spec, a, b, w, t, color, paint)
    s.where = where


def _pipeline(s, x, spec, a, b, w, t, color, paint):
    """2 to 4 stations with things moving between them. `blocked` sends one of them away."""
    c, stops = s.c, spec["pipeline"]
    if not 2 <= len(stops) <= 4:
        raise SceneError("`pipeline` takes 2 to 4 entries.")
    gap = 34 if len(stops) < 4 else 22
    nw, nh = (w - gap * (len(stops) - 1)) / len(stops), 70
    cy, centers = b + nh / 2, [a + nw / 2 + i * (nw + gap) for i in range(len(stops))]
    for p, q in zip(centers, centers[1:]):
        s.connector([(p + nw / 2, cy), (q - nw / 2, cy)], layer="front")
    blocked, trip = spec.get("blocked"), .62 * (len(stops) - 1)
    ends = s.dur - .7
    wave = 0
    while t + trip < ends and wave < 3:  # a few of them, so it reads as continuous work
        bad = blocked and wave == 1
        stop = centers[blocked["at"]] if bad else centers[-1]
        route = [(centers[0], cy), (stop, cy)] + ([(stop, b + nh + 26)] if bad else [])
        s.packet(route, t, t + trip, c["bad"] if bad else paint, "front")
        t, wave = t + trip * .85 + .25, wave + 1
    if blocked:
        if not 0 <= blocked.get("at", -1) < len(stops):
            raise SceneError("`blocked` needs `at`: the position of the station, starting at 0.")
        cx = centers[blocked["at"]]
        s.connector([(cx, b + nh), (cx, b + nh + 18)], c["bad"], dashed=True, arrow=False, layer="front")
        s.add(f'<circle cx="{cx:.1f}" cy="{b + nh + 28:.1f}" r="10" fill="{c["bg"]}" stroke="{c["bad"]}" stroke-width="2"/>'
              f'<path d="M-3.4-3.4L3.4 3.4M3.4-3.4L-3.4 3.4" transform="translate({cx:.1f} {b + nh + 28:.1f})" stroke="{c["bad"]}" stroke-width="2.2" stroke-linecap="round"/>')
        right = a + w - cx - 18
        if right >= cx - a - 18:
            s.box(cx + 17, b + nh + 16, right, 24, x.t(blocked.get("label")), 12.5, 600)
        else:
            s.box(a, b + nh + 16, cx - a - 17, 24, x.t(blocked.get("label")), 12.5, 600, align="end")
    for stop, cx in zip(stops, centers):
        s.rect(cx - nw / 2, b, nw, nh, c["panel2"], c["line"], 12)
        s.add(draw(stop.get("object", "box"), c, cx, b + 27, .6, color))
        s.box(cx - nw / 2 + 4, b + 46, nw - 8, 20, x.t(stop["label"]), 12.5, 650, align="middle", minimum=10.5)


def _terminal(s, x, spec, a, b, w, t, color, paint):
    """A window with real commands (up to 5), or `count` of them drawn as lines."""
    c, lines, count = s.c, spec["terminal"] if isinstance(spec["terminal"], list) else [], spec.get("count", 0)
    s.rect(a, b, w, 118, c["bg"], c["line"], 11)
    s.add(f'<path d="M{a:.1f} {b + 25:.1f}h{w:.1f}" stroke="{c["line"]}"/>')
    s.box(a + 12, b + 2, w * .5 - 14, 22, x.t(spec.get("window", "terminal")), 12, 650, mono=True)
    if spec.get("note"):
        s.box(a + w * .5, b + 2, w * .5 - 12, 22, x.t(spec["note"]), 12, 600, color, "end")
    if lines:
        if len(lines) > 5:
            raise SceneError("`terminal` takes up to 5 commands. Use `count` for more.")
        for i, line in enumerate(lines):
            with s.group(s.lit(t + i * .35, .15)):
                s.text(a + 12, b + 43 + i * 16, "$", 12, 700, color, mono=True)
                s.box(a + 26, b + 31 + i * 16, w - 38, 16, x.t(line), 12, 500, mono=True, minimum=10.5)
        return
    if not 1 <= count <= 20:
        raise SceneError("`terminal` takes a list of commands, or `true` with `count` from 1 to 20.")
    cols = 1 if count <= 5 else 2 if count <= 14 else 3
    rows = math.ceil(count / cols)
    step, cw = min(16, 80 / rows), (w - 20) / cols
    for i in range(count):
        px, py = a + 12 + (i // rows) * cw, b + 31 + (i % rows + .5) * step
        size = (.46 + .4 * ((i * 37) % 11) / 10) * (cw - 26)
        s.add(f'<path d="M{px:.1f} {py - 3:.1f}l3.2 3-3.2 3" fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
              f'<path d="M{px + 10:.1f} {py:.1f}h{size:.1f}" stroke="{c["sub"]}" stroke-width="3.4" stroke-linecap="round" opacity=".75"/>')
    for k in range(cols):  # one cover per column, sliding down a line at a time
        n_rows = min(rows, count - k * rows)
        begin, stop, full = t + k * 1.1, t + (k + 1) * 1.1, rows * step
        px = a + 8 + k * cw
        s.defs.append(f'<clipPath id="{s.uid}v{len(s.defs)}"><rect x="{px:.1f}" y="{b + 30:.1f}" width="{cw:.1f}" height="{full + 1:.1f}"/></clipPath>')
        clip = f"{s.uid}v{len(s.defs) - 1}"
        frames = [(0, "opacity:1;transform:translateY(0)"), (begin, f"opacity:1;transform:translateY(0);animation-timing-function:steps({n_rows},end)"),
                  (stop, f"opacity:1;transform:translateY({full:.1f}px)"), (s.dur - .02, f"opacity:1;transform:translateY({full:.1f}px)"), (s.dur, "opacity:1;transform:translateY(0)")]
        s.add(f'<g clip-path="url(#{clip})"><rect class="{s.uid}x" opacity="0" x="{px:.1f}" y="{b + 30:.1f}" width="{cw:.1f}" height="{full + 1:.1f}" fill="{c["bg"]}" style="{s.keyframes(frames, "linear")}"/></g>')


def _track(s, x, spec, a, b, w, t, color, paint):
    """Cells in a row (days, months, regions), with a mark on the ones listed in `on`."""
    c, cells, on = s.c, spec["track"], spec.get("on", [])
    if not 2 <= len(cells) <= 12 or any(not isinstance(i, int) or not 0 <= i < len(cells) for i in on):
        raise SceneError("`track` takes 2 to 12 cells, and `on` lists positions starting at 0.")
    s.box(a + 2, b, w * .5, 20, x.t(spec.get("label")), 12.5, 500, c["sub"])
    s.box(a + w * .5, b, w * .5 - 2, 20, x.t(spec.get("value")), 14, 700, color, "end")
    gap = 6
    cw = (w - gap * (len(cells) - 1)) / len(cells)
    for i, cell in enumerate(cells):
        px, hot = a + i * (cw + gap), i in on
        s.rect(px, b + 24, cw, 27, c["panel2"], c["line"], 7)
        s.box(px - 2, b + 54, cw + 4, 17, x.t(cell), 11.5, 700 if hot else 400, c["ink"] if hot else c["sub"], "middle", minimum=10.5)
        if hot:
            cx, at = px + cw / 2, t + on.index(i) * .22
            back = c["on_fill"] if paint == c["fill"] else c["bg"]
            s.add(f'<g style="{s.shown(at)}"><circle cx="{cx:.1f}" cy="{b + 37.5:.1f}" r="8.5" fill="{paint}"/><path d="M-3.6 0L-1 2.8L4-3" transform="translate({cx:.1f} {b + 37.5:.1f})" '
                  f'fill="none" stroke="{back}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>')
