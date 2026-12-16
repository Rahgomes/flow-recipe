"""The scene: one clock, four drawing layers, measured text and the file contract.

Contract of every file: no script, no external font or image, real text, a complete picture when
nothing moves (reduced motion, print, `#still`), ids that never clash with another scene on the page.
"""
import base64
import hashlib
import math
import unicodedata
from html import escape
from pathlib import Path

from .objects import draw

SANS = "Inter,ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
EASE = "cubic-bezier(.22,.8,.3,1)"
DIM = .48


class SceneError(ValueError):
    """A problem in the scene, written so the author knows what to change."""


# ---------- text measuring, without a browser ----------
# Calibrated on the widest common fallback (DejaVu/Verdana), so narrower fonts always fit.
_WIDTHS = {**{c: .30 for c in "ijl.,:;'|!I`"}, **{c: .38 for c in "ftr()[]{}/\\-\" "},
           **{c: .90 for c in "mwMW@%"}, **{c: .72 for c in "ABCDEFGHJKLNOPQRSTUVXYZ&"},
           **{c: .62 for c in "+=<>~#$"}}


def char_width(ch):
    if unicodedata.combining(ch):
        return 0
    if unicodedata.east_asian_width(ch) in "WF":
        return 1.0
    plain = unicodedata.normalize("NFD", ch)[0]
    return _WIDTHS.get(plain, .58)


def text_width(text, size, weight=400, mono=False):
    if mono:
        return sum(1.0 if unicodedata.east_asian_width(c) in "WF" else .605 for c in text) * size
    return sum(map(char_width, text)) * size * (1.17 if weight >= 600 else 1.05)


def _pieces(text):
    """Words, or single characters for scripts written without spaces."""
    out = []
    for word in text.split():
        if any(unicodedata.east_asian_width(c) in "WF" for c in word):
            out += [(c, i == 0) for i, c in enumerate(word)]
        else:
            out.append((word, True))
    return out


def wrap(text, width, size, weight=400, mono=False):
    """Lines that fit `width`, or None when one word alone does not fit. Never splits a word."""
    lines = []
    for paragraph in str(text).split("\n"):
        line = ""
        for piece, spaced in _pieces(paragraph):
            if text_width(piece, size, weight, mono) > width:
                return None
            joined = f"{line} {piece}" if line and spaced else line + piece
            if line and text_width(joined, size, weight, mono) > width:
                lines.append(line)
                line = piece
            else:
                line = joined
        lines.append(line)
    return lines


def balance(text, width, size, weight, mono, lines):
    """Same number of lines, with similar lengths: no single word left alone at the end."""
    if 1 < len(lines) <= 3:
        for part in range(95, 45, -5):
            tighter = wrap(text, width * part / 100, size, weight, mono)
            if not tighter or len(tighter) > len(lines):
                break
            lines = tighter
    return lines


# ---------- geometry ----------
def n(value):
    return f"{value:.2f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)


def clean(points):
    """Drops repeated points and the middle of straight runs."""
    out = []
    for p in points:
        if out and math.dist(out[-1], p) < .5:
            continue
        if len(out) > 1:
            (ax, ay), (bx, by) = out[-2], out[-1]
            if abs((bx - ax) * (p[1] - by) - (by - ay) * (p[0] - bx)) < .5 and \
                    (bx - ax) * (p[0] - bx) + (by - ay) * (p[1] - by) > 0:
                out[-1] = p
                continue
        out.append(p)
    return out


def rounded(points, radius=10):
    pts = clean(points)
    d = [f"M{n(pts[0][0])} {n(pts[0][1])}"]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        r = min(radius, math.dist(a, b) / 2, math.dist(b, c) / 2)
        p = [b[i] + (a[i] - b[i]) * r / math.dist(a, b) for i in (0, 1)]
        q = [b[i] + (c[i] - b[i]) * r / math.dist(b, c) for i in (0, 1)]
        d.append(f"L{n(p[0])} {n(p[1])}Q{n(b[0])} {n(b[1])} {n(q[0])} {n(q[1])}")
    d.append(f"L{n(pts[-1][0])} {n(pts[-1][1])}")
    return "".join(d)


class Scene:
    def __init__(self, width, height, duration, colors, uid="scene", lang="en"):
        self.w, self.h, self.dur, self.c, self.lang = width, height, duration, colors, lang
        self.uid = "r" + hashlib.sha1(uid.encode()).hexdigest()[:6]
        self.layers = {"back": [], "lines": [], "moving": [], "front": []}
        self.css, self.defs, self._names = [], [], {}
        self.title = self.desc = ""
        self.brand_left = float("inf")
        self.steps, self.problems, self.where = [], [], ""

    # ---------- clock ----------
    def keyframes(self, frames, ease=EASE):
        """frames: [(seconds, 'css')]. Returns the style that plays them once per loop."""
        out, last = [], -1.0
        for t, css in sorted(frames, key=lambda f: f[0]):
            pct = max(0.0, min(100.0, 100 * t / self.dur))
            pct = pct if pct > last else min(100.0, last + .01)
            last = pct
            out.append(f"{n(round(pct, 2))}%{{{css}}}")
        body = "".join(out)
        key = (body, ease)
        if key not in self._names:
            self._names[key] = f"{self.uid}k{len(self._names)}"
            self.css.append(f"@keyframes {self._names[key]}{{{body}}}")
        return f"animation:{self._names[key]} {n(float(self.dur))}s {ease} infinite"

    @property
    def animations(self):
        return len(self._names)

    def lit(self, t, dim=DIM):
        """Dim from the first frame, full from t until the loop ends. Still frame: full."""
        end = self.dur - .45
        if t <= .05:
            return ""
        return self.keyframes([(0, f"opacity:{dim}"), (t, f"opacity:{dim}"), (t + .4, "opacity:1"),
                               (end, "opacity:1"), (self.dur, f"opacity:{dim}")])

    def shown(self, t0, t1=None, fade=.25):
        """Visible only between t0 and t1 (or until the loop ends)."""
        if t1 is None:
            return self.keyframes([(0, "opacity:0"), (t0, "opacity:0"), (t0 + fade, "opacity:1"),
                                   (self.dur - .45, "opacity:1"), (self.dur, "opacity:0")])
        return self.keyframes([(0, "opacity:0"), (t0, "opacity:0"), (t0 + fade, "opacity:1"),
                               (t1 - fade, "opacity:1"), (t1, "opacity:0"), (self.dur, "opacity:0")])

    def grow(self, t0, t1, axis="X"):
        return self.keyframes([(0, f"transform:scale{axis}(0)"), (t0, f"transform:scale{axis}(0)"),
                               (t1, f"transform:scale{axis}(1);opacity:1"),
                               (self.dur - .45, f"transform:scale{axis}(1);opacity:1"), (self.dur, f"transform:scale{axis}(1);opacity:0")])

    # ---------- drawing ----------
    def add(self, markup, layer="front"):
        self.layers[layer].append(markup)

    def group(self, style="", still=True, transform="", layer="front"):
        """Use as `with scene.group(...)`. still=False: gone when nothing moves."""
        return _Group(self, style, still, transform, layer)

    def rect(self, x, y, w, h, fill, stroke=None, r=12, width=1.2, extra="", layer="front"):
        line = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
        self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}" fill="{fill}"{line}{extra}/>', layer)

    def card(self, x, y, w, h, accent=None, r=14, fill=None):
        """Surface with a soft drop and a lit top edge. No filters, so it stays cheap to paint."""
        self.rect(x, y + 4, w, h, "#000", r=r, extra=' opacity=".13"')
        self.rect(x, y, w, h, fill or self.c["panel"], self.c["line"], r)
        if accent:
            self.rect(x + 18, y - .6, min(w - 36, 46), 2.4, accent, r=1.2)

    def text(self, x, y, value, size=13, weight=400, color=None, anchor="start", mono=False, extra=""):
        self.add(f'<text x="{n(x)}" y="{n(y)}" font-size="{n(size)}" font-weight="{weight}" fill="{color or self.c["ink"]}"'
                 f'{"" if anchor == "start" else f" text-anchor={chr(34)}{anchor}{chr(34)}"}'
                 f'{" class=" + chr(34) + self.uid + "m" + chr(34) if mono else ""}{extra}>{escape(str(value), quote=False)}</text>')

    def fit(self, value, w, h, size, weight=400, mono=False, minimum=11):
        """Largest size from `size` down to `minimum` at which the text fits, with its lines."""
        s = float(size)
        while s >= minimum:
            lines = wrap(value, w, s, weight, mono)
            if lines and len(lines) * s * 1.3 <= h + .5:
                return s, balance(value, w, s, weight, mono, lines)
            s -= .5
        room = max(1, int(w / (minimum * .56))) * max(1, int(h / (minimum * 1.3)))
        raise SceneError(f"{self.where + ': ' if self.where else ''}text too long for the {'tall' if self.w < 600 else 'wide'} format "
                         f"({self.lang}, about {room} characters fit): {str(value)!r}")

    def box(self, x, y, w, h, value, size=13, weight=400, color=None, align="start", mono=False, valign="middle", minimum=11):
        """Text inside a box: wraps on words, shrinks to 11px at most. What still does not fit is a problem."""
        try:
            s, lines = self.fit(value, w, h, size, weight, mono, minimum)
        except SceneError as err:
            self.problems.append(str(err))  # all of them are reported together
            return 0
        step = s * 1.3
        top = y + {"top": 0, "middle": (h - len(lines) * step) / 2, "bottom": h - len(lines) * step}[valign]
        ax = {"start": x, "middle": x + w / 2, "end": x + w}[align]
        box = f' data-box="{n(x)} {n(y)} {n(w)} {n(h)}"'
        for i, line in enumerate(lines):
            self.text(ax, round(top + s * 1.0 + i * step, 2), line, s, weight, color, align, mono, box)
        return len(lines) * step

    def pill(self, cx, cy, value, color=None, size=11.5, fill=None, weight=600, mono=False):
        w = text_width(value, size, weight, mono) + 18
        self.rect(cx - w / 2, cy - 11, w, 22, fill or self.c["panel2"], self.c["line"], 11)
        self.text(cx, cy + size * .35, value, size, weight, color or self.c["ink"], "middle", mono,
                  f' data-box="{n(cx - w / 2)} {n(cy - 11)} {n(w)} 22"')
        return w

    def connector(self, points, color=None, dashed=False, arrow=True, layer="lines"):
        color = color or self.c["line"]
        pts = clean(points)
        dash = ' stroke-dasharray="4 5"' if dashed else ""
        self.add(f'<path d="{rounded(pts)}" fill="none" stroke="{color}" stroke-width="1.8"{dash}/>', layer)
        if arrow:
            (ax, ay), (bx, by) = pts[-2], pts[-1]
            deg = math.degrees(math.atan2(by - ay, bx - ax))
            self.add(f'<path d="M-7-4.5L1 0L-7 4.5" transform="translate({n(bx)} {n(by)}) rotate({n(deg)})" fill="none" '
                     f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>', layer)

    def trace(self, points, t0, t1, color=None, layer="lines", arrow=False):
        """The same line, drawn in color between t0 and t1. Still frame: drawn."""
        hide = "stroke-dashoffset:1"
        style = self.keyframes([(0, hide), (t0, hide), (t1, "stroke-dashoffset:0;opacity:1"),
                                (self.dur - .45, "stroke-dashoffset:0;opacity:1"), (self.dur, "stroke-dashoffset:0;opacity:0")], "linear")
        self.add(f'<path d="{rounded(points)}" pathLength="1" stroke-dasharray="1 1.1" fill="none" stroke="{color or self.c["accent"]}" '
                 f'stroke-width="2.4" style="{style}"/>', layer)
        if arrow:
            (ax, ay), (bx, by) = clean(points)[-2:]
            self.add(f'<g style="{self.shown(t1 - .1, fade=.15)}"><path d="M-7-4.5L1 0L-7 4.5" transform="translate({n(bx)} {n(by)}) rotate({n(math.degrees(math.atan2(by - ay, bx - ax)))})" '
                     f'fill="none" stroke="{color or self.c["accent"]}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></g>', layer)

    def packet(self, points, t0, t1, color=None, layer="moving", carry=None):
        """A comet that follows exactly the points of a line, at constant speed. `carry` puts an object on it."""
        color = color or self.c["fill"]
        pts = clean(points)
        length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))

        def at(p, deg, opacity):
            return f"opacity:{opacity};transform:translate({n(round(p[0], 1))}px,{n(round(p[1], 1))}px) rotate({n(round(deg, 1))}deg)"
        angles = [math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(pts, pts[1:])]
        for i in range(1, len(angles)):  # shortest turn, so the tail never spins around
            angles[i] = angles[i - 1] + (angles[i] - angles[i - 1] + 180) % 360 - 180
        frames, done = [(0, at(pts[0], angles[0], 0)), (max(0, t0 - .12), at(pts[0], angles[0], 0)), (t0, at(pts[0], angles[0], 1))], 0
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            done += math.dist(a, b)
            t = t0 + (t1 - t0) * done / length
            frames.append((t, at(b, angles[i], 1)))
            if i + 1 < len(angles):
                frames.append((t + .04, at(b, angles[i + 1], 1)))
        frames += [(t1 + .16, at(pts[-1], angles[-1], 0)), (self.dur, at(pts[-1], angles[-1], 0))]
        if carry:  # upright, so no rotation
            frames = [(t, css.split(" rotate(")[0]) for t, css in frames]
            self.add(f'<g class="{self.uid}x" opacity="0" style="{self.keyframes(frames, "linear")}"><circle r="19" fill="{color}" opacity=".22"/>'
                     f'<circle r="15" fill="{self.c["bg"]}" stroke="{color}" stroke-width="2"/>{draw(carry, self.c, 0, 0, .35)}</g>', layer)
            return
        self.add(f'<g class="{self.uid}x" opacity="0" style="{self.keyframes(frames, "linear")}">'
                 f'<path d="M0-4.5L-30 0L0 4.5Z" fill="{color}" opacity=".4"/><circle r="10" fill="{color}" opacity=".18"/>'
                 f'<circle r="5.2" fill="{color}"/><circle r="2" fill="#fff"/></g>', layer)

    def ping(self, x, y, w, h, times, color=None, r=14):
        """Outline that flashes on arrival, at each time given."""
        frames = [(0, "opacity:0"), (self.dur, "opacity:0")]
        for t in times:
            frames += [(t - .02, "opacity:0"), (t + .18, "opacity:1"), (t + 1.0, "opacity:0")]
        self.add(f'<rect class="{self.uid}x" x="{n(x - 3)}" y="{n(y - 3)}" width="{n(w + 6)}" height="{n(h + 6)}" rx="{r + 3}" fill="none" '
                 f'stroke="{color or self.c["accent"]}" stroke-width="2.2" opacity="0" style="{self.keyframes(frames)}"/>')

    def badge(self, x, y, kind, t):
        """ok / bad / warn mark that stays after t."""
        mark = {"ok": "M-4 0L-1 3L4.5-3.5", "bad": "M-3.4-3.4L3.4 3.4M3.4-3.4L-3.4 3.4", "warn": "M0-4.2V1M0 4V4.2"}
        if kind not in mark:
            raise SceneError(f"Unknown mark {kind!r}. Use ok, bad or warn.")
        self.add(f'<g transform="translate({n(x)} {n(y)})"><g style="{self.shown(t)}"><circle r="10" fill="{self.c["bg"]}" stroke="{self.c[kind]}" '
                 f'stroke-width="2"/><path d="{mark[kind]}" fill="none" stroke="{self.c[kind]}" stroke-width="2.2" stroke-linecap="round" '
                 f'stroke-linejoin="round"/></g></g>')

    def captions(self, y, items, size=14.5):
        """One line at a time under the drawing. The still frame keeps the last one."""
        for i, (t0, t1, value) in enumerate(items):
            last = i == len(items) - 1
            style = self.shown(t0, None if last else t1)
            with self.group(style, still=last):
                self.box(28, y, self.w - 56, 44, value, size, 500, self.c["sub"], "middle")

    def progress(self, y):
        """One small bar per step, filled as the story advances."""
        count, w = len(self.steps), 20
        left = (self.w - count * w - (count - 1) * 6) / 2
        if left + count * (w + 6) + 6 > self.brand_left:  # narrow scene: the brand keeps the right side
            left = 22
            w = min(w, (self.brand_left - 18 - left) / count - 6)
        for i, t in enumerate(self.steps):
            x = left + i * (w + 6)
            self.rect(x, y, w, 3.4, self.c["line"], r=1.7)
            self.rect(x, y, w, 3.4, self.c["fill"], r=1.7, extra=f' style="{self.shown(t)}"')

    def brand(self, name, logo=None):
        if not name:
            return
        width = text_width(name, 11, 600)
        self.brand_left = self.w - 22 - width - (22 if logo else 0)
        self.text(self.w - 22, self.h - 13, name, 11, 600, self.c["sub"], "end")
        if logo:
            path = Path(logo)
            kind = {".png": "image/png", ".svg": "image/svg+xml", ".webp": "image/webp"}.get(path.suffix.lower())
            if not kind:
                raise SceneError("The brand logo must be a .png, .svg or .webp file.")
            data = path.read_bytes()
            if len(data) > 40_000:
                raise SceneError(f"The brand logo has {len(data) // 1000} KB. Use one under 40 KB: it is embedded in every file.")
            self.add(f'<image x="{n(self.w - 22 - width - 22)}" y="{self.h - 25}" width="16" height="16" '
                     f'href="data:{kind};base64,{base64.b64encode(data).decode()}"/>')

    # ---------- output ----------
    def svg(self):
        if self.problems:
            raise SceneError("\n  ".join(dict.fromkeys(self.problems)))
        u, c = self.uid, self.c
        grid = (f'<pattern id="{u}g" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="{c["line"]}" opacity=".38"/></pattern>')
        back = (f'<linearGradient id="{u}b" x2="1" y2="1"><stop stop-color="{c["bg"]}"/><stop offset="1" stop-color="{c["bg2"]}"/></linearGradient>'
                f'<radialGradient id="{u}h" gradientUnits="userSpaceOnUse" cx="{n(self.w * .82)}" cy="0" r="{n(self.w * .42)}"><stop stop-color="{c["accent"]}" stop-opacity=".16"/><stop offset="1" stop-color="{c["accent"]}" stop-opacity="0"/></radialGradient>')
        still = "*{animation:none!important}"
        css = (f'#{u} text{{font-family:{SANS}}}#{u} text.{u}m{{font-family:{MONO};white-space:pre}}' + "".join(self.css)
               + f"@media (prefers-reduced-motion:reduce){{#{u} {still}}}#still:target {still}")
        frame = (f'<rect x=".6" y=".6" width="{self.w - 1.2}" height="{self.h - 1.2}" rx="18" fill="url(#{u}b)" stroke="{c["line"]}" stroke-width="1.2"/>'
                 f'<rect x="1" y="1" width="{self.w - 2}" height="{self.h - 2}" rx="17" fill="url(#{u}g)"/>'
                 f'<rect x="1" y="1" width="{self.w - 2}" height="{self.h - 2}" rx="17" fill="url(#{u}h)"/>')
        body = "\n".join(x for k in ("back", "lines", "moving", "front") for x in self.layers[k])
        steps = " ".join(n(round(t, 2)) for t in self.steps)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" id="still" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" '
                f'aria-labelledby="{u}t {u}d" lang="{self.lang}" data-duration="{n(float(self.dur))}" data-steps="{steps}">\n<title id="{u}t">{escape(self.title)}</title>'
                f'<desc id="{u}d">{escape(self.desc)}</desc>\n<style>{css}</style>\n<defs>{grid}{back}{"".join(self.defs)}</defs>\n'
                f'<g id="{u}">{frame}\n{body}\n</g></svg>\n')


class _Group:
    def __init__(self, scene, style, still, transform, layer):
        self.s, self.style, self.still, self.transform, self.layer = scene, style, still, transform, layer

    def __enter__(self):
        a = f' transform="{self.transform}"' if self.transform else ""
        b = f' style="{self.style}"' if self.style else ""
        c = "" if self.still else ' opacity="0"'
        # An outer group holds the position: a CSS transform would replace the attribute.
        self.s.add(f"<g{a}><g{b}{c}>" if a and b else f"<g{a}{b}{c}>", self.layer)
        self.double = bool(a and b)
        return self.s

    def __exit__(self, *_):
        self.s.add("</g></g>" if self.double else "</g>", self.layer)
