"""Drawn objects, 64x64, centered on 0,0. Two brand tones plus neutrals, so they follow any theme.

A = accent, B = second accent, P = panel, S = raised panel, L = line, I = ink, G = background.
"""
import re


def _r(x, y, w, h, r, f, s="L", extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{s}" {extra}/>'


def _p(d, f="none", s="L", w=1.6, extra=""):
    return f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{w}" {extra}/>'


def _c(x, y, r, f, s="none"):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{s}"/>'


def _bars(x, y, widths, gap=7, color="L"):
    return "".join(_p(f"M{x} {y + i * gap}h{w}", s=color, w=2.6) for i, w in enumerate(widths))


_SHIELD = "M0-27L22-19V-2C22 13 13 22 0 28C-13 22-22 13-22-2V-19Z"
_DB = "M-21-18V18C-21 23-12 27 0 27S21 23 21 18V-18"

OBJECTS = {
    "phone": _r(-16, -29, 32, 58, 7, "S", "A") + _r(-12, -24, 24, 46, 4, "G") + _r(-5, -27.4, 10, 2, 1, "L", "none")
             + _r(-9, -20, 18, 12, 3, "A", "none", 'opacity=".28"') + _bars(-8, -2, (16, 11)) + _r(-9, 11, 18, 7, 3.5, "A", "none"),
    "laptop": _r(-25, -22, 50, 34, 4, "S", "A") + _r(-21, -18, 42, 26, 2, "G") + _p("M-13-8l5 5-5 5M-4 2h9", s="A", w=2.4)
              + _p("M-31 14H31L27 21H-27Z", "S", "A") + _p("M-6 17h12", s="L", w=2),
    "browser": _r(-28, -23, 56, 46, 6, "S", "A") + _p("M-28-11H28", s="A") + _c(-21, -17, 2, "bad") + _c(-14, -17, 2, "warn") + _c(-7, -17, 2, "ok")
               + _r(-22, -5, 20, 22, 3, "A", "none", 'opacity=".28"') + _bars(4, -2, (18, 12, 16)),
    "server": "".join(_r(-25, y, 50, 16, 4, "S", "A") + _c(-17, y + 8, 2.4, "ok") + _c(-10, y + 8, 2.4, "A") + _p(f"M2 {y + 6}h16M2 {y + 10.5}h16", s="L", w=2) for y in (-27, -8, 11)),
    "database": _p(_DB, "S", "A") + _p("M-21-18C-21-13-12-9 0-9S21-13 21-18S12-27 0-27S-21-23-21-18Z", "A", "A", 1.6, 'fill-opacity=".35"')
                + _p("M-21-4C-21 1-12 5 0 5S21 1 21-4M-21 9C-21 14-12 18 0 18S21 14 21 9", s="A") + _c(13, 5, 2, "ok") + _c(13, 18, 2, "ok"),
    "cloud": _p("M-16 18C-26 18-30 11-29 4C-28-3-22-7-16-7C-14-18-5-23 4-21C12-19 16-13 17-7C25-7 30-1 29 6C28 13 23 18 16 18Z", "S", "A") + _p("M0 9V-7M-6-2L0-8L6-2", s="A", w=2.6),
    "queue": _r(-30, -14, 60, 28, 7, "S", "A") + "".join(_r(x, -8, 12, 16, 3, f, "none", f'opacity="{o}"') for x, f, o in ((-23, "A", .35), (-7, "A", .65), (9, "A", 1))) + _p("M24-4l4 4-4 4", s="A", w=2),
    "envelope": _r(-27, -19, 54, 38, 5, "S", "A") + _p("M-26-16L0 5L26-16", s="A", w=2) + _p("M-26 17L-8-1M26 17L8-1", s="L") + _c(19, -17, 7, "B"),
    "document": _p("M-20-28H8L20-16V28H-20Z", "S", "A") + _p("M8-28V-16H20", "A", "A", 1.6, 'fill-opacity=".35"') + _bars(-12, -8, (16, 24, 24, 14), 8),
    "lock": _p("M-12-5V-14C-12-29 12-29 12-14V-5", s="A", w=4) + _r(-20, -6, 40, 32, 7, "S", "A") + _c(0, 7, 4, "A") + _p("M0 9V16", s="A", w=3),
    "shield": _p(_SHIELD, "S", "A", 2) + _p("M0-27L22-19V-2C22 13 13 22 0 28Z", "A", "none", 1, 'opacity=".2"') + _p("M-9 0L-2 7L11-8", s="A", w=3.6),
    "key": _c(-12, -6, 13, "S", "A") + _c(-12, -6, 5, "G", "A") + _p("M-2 2L22 24M12 15L18 9M18 20L23 15", s="A", w=3.6),
    "person": _c(0, -12, 12, "S", "A") + _p("M-24 27C-24 10-14 4 0 4S24 10 24 27Z", "S", "A") + _p("M-9 5C-7 13 7 13 9 5", s="A") + _c(-4, -13, 1.6, "I") + _c(4, -13, 1.6, "I") + _p("M-3.5-6.5H3.5", s="I", w=1.6),
    "team": _c(-17, -8, 8, "S", "L") + _p("M-31 20C-31 8-25 4-17 4S-3 8-3 20Z", "S", "L") + _c(17, -8, 8, "S", "L") + _p("M3 20C3 8 9 4 17 4S31 8 31 20Z", "S", "L") + _c(0, -12, 10, "S", "A") + _p("M-17 26C-17 9-10 3 0 3S17 9 17 26Z", "S", "A"),
    "robot": _p("M0-20V-28", s="A", w=2) + _c(0, -28, 3, "B") + _r(-22, -20, 44, 32, 9, "S", "A") + _r(-15, -13, 30, 17, 7, "G") + _c(-7, -5, 3.2, "A") + _c(7, -5, 3.2, "A") + _p("M-28-8V3M28-8V3", s="A", w=3) + _p("M-14 27V20C-14 15-9 15-5 15H5C9 15 14 15 14 20V27", "S", "A"),
    "chip": _r(-18, -18, 36, 36, 6, "S", "A") + _r(-9, -9, 18, 18, 4, "A", "none", 'opacity=".9"') + _p("M-9-18V-26M0-18V-26M9-18V-26M-9 18V26M0 18V26M9 18V26M-18-9H-26M-18 0H-26M-18 9H-26M18-9H26M18 0H26M18 9H26", s="A", w=2),
    "code": _r(-28, -23, 56, 46, 6, "S", "A") + _p("M-12-9L-20 0L-12 9M12-9L20 0L12 9M4-12L-4 12", s="A", w=3),
    "branch": _p("M-14-14V14M-14 6C-14-6 14 2 14-10", s="A", w=3) + _c(-14, -19, 7, "S", "A") + _c(-14, 19, 7, "S", "A") + _c(14, -16, 7, "A", "A"),
    "gear": "".join(_r(-5, -28, 10, 13, 3, "S", "A", f'transform="rotate({a})"') for a in range(0, 360, 45)) + _c(0, 0, 19, "S", "A") + _c(0, 0, 8, "A"),
    "chart": _r(-28, -25, 56, 50, 6, "S", "A") + _r(-19, 4, 9, 13, 2, "A", "none", 'opacity=".45"') + _r(-5, -5, 9, 22, 2, "A", "none", 'opacity=".7"') + _r(9, -15, 9, 32, 2, "A", "none"),
    "clock": _c(0, 0, 26, "S", "A") + _c(0, 0, 20, "G") + _p("M0-12V0L9 6", s="A", w=3.2) + _p("M0-18V-17M0 17V18M-18 0H-17M17 0H18", s="I", w=2),
    "bell": _p("M-20 15C-14 9-16-2-14-9C-12-19-6-23 0-23S12-19 14-9C16-2 14 9 20 15Z", "S", "A") + _p("M-6 20C-5 26 5 26 6 20", s="A", w=2.6) + _c(14, -17, 7, "B"),
    "store": _p("M-23-6V25H23V-6", "S", "A") + _p("M-27-24H27L30-8H-30Z", "A", "A", 1.6, 'fill-opacity=".35"') + _p("M-30-8C-28 0-17 0-15-8C-13 0-2 0 0-8C2 0 13 0 15-8C17 0 28 0 30-8", "S", "A") + _r(-16, 6, 13, 19, 2, "G") + _r(3, 6, 14, 10, 2, "A", "none", 'opacity=".4"'),
    "cart": _p("M-29-20H-20L-11 10H17L25-12H-17", "S", "A", 2.4) + _p("M-8-5H20M-6 3H18", s="L") + _c(-7, 19, 5, "A") + _c(13, 19, 5, "A"),
    "card": _r(-29, -20, 58, 40, 6, "S", "A") + _r(-29, -11, 58, 8, 0, "A", "none") + _r(-22, 3, 11, 8, 2, "B", "none") + _p("M2 11H22", s="L", w=2.6),
    "coin": _c(0, 0, 25, "S", "A") + _c(0, 0, 19, "G", "L") + _p("M7-8C3-13-8-12-8-5C-8 2 8-1 8 6C8 13-4 13-8 8M0-15V15", s="A", w=2.8),
    "package": _p("M0-28L26-15V14L0 28L-26 14V-15Z", "S", "A") + _p("M-26-15L0-2L26-15M0-2V28", s="A") + _p("M-13-21.5L13-8.5V2", s="B", w=3),
    "truck": _r(-30, -16, 34, 30, 4, "S", "A") + _p("M4-7H18L28 4V14H4Z", "A", "A", 1.6, 'fill-opacity=".3"') + _c(-17, 17, 6, "G", "A") + _c(16, 17, 6, "G", "A") + _bars(-23, -6, (18, 12)),
    "globe": _c(0, 0, 26, "S", "A") + _p("M-26 0H26M0-26C-16-12-16 12 0 26C16 12 16-12 0-26M-22-13C-12-8 12-8 22-13M-22 13C-12 8 12 8 22 13", s="A"),
    "search": _c(-5, -5, 18, "S", "A") + _c(-5, -5, 12, "G") + _p("M9 9L25 25", s="A", w=6) + _p("M-11-8C-9-12-5-13-2-12", s="A", w=2),
    "folder": _p("M-28-18H-8L-2-11H28V22H-28Z", "S", "A") + _p("M-28-3H28V22H-28Z", "A", "A", 1.6, 'fill-opacity=".28"'),
    "rocket": _p("M0-30C12-20 14-6 10 12H-10C-14-6-12-20 0-30Z", "S", "A") + _p("M-11 0L-21 12V20L-10 13M11 0L21 12V20L10 13", "A", "A", 1.6, 'fill-opacity=".35"') + _c(0, -9, 5, "G", "A") + _p("M-5 17L0 30L5 17Z", "B", "none"),
    "flag": _p("M-16 28V-27", s="A", w=3.2) + _p("M-15-26C-4-32 4-18 20-25V2C4 9-4-5-15 1Z", "A", "A", 1.6, 'fill-opacity=".4"'),
    "idea": _p("M-9 13C-9 5-19 1-19-10C-19-21-10-28 0-28S19-21 19-10C19 1 9 5 9 13Z", "S", "A") + _p("M-6-8L0-2L6-8M0-2V13", s="A", w=2) + _p("M-8 18H8M-5 24H5", s="A", w=2.8),
    "filter": _p("M-27-23H27L8 2V23L-8 15V2Z", "S", "A", 2) + _p("M-18-15H18", s="A", w=3),
    "inbox": _p("M-28 2L-18-22H18L28 2V23H-28Z", "S", "A") + _p("M-28 2H-11C-10 12 10 12 11 2H28", "G", "A") + _p("M0-16V-3M-6-8L0-2L6-8", s="A", w=2.4),
    "cache": _p("M4-29L-19 4H-2L-5 29L20-7H3Z", "A", "A", 1.6, 'fill-opacity=".4"'),
    "api": _r(-29, -16, 58, 32, 9, "S", "A") + _p("M-17-6L-22 0L-17 6M17-6L22 0L17 6", s="A", w=2.4) + _c(-8, 0, 2.6, "A") + _c(0, 0, 2.6, "A") + _c(8, 0, 2.6, "A"),
    "image": _r(-28, -22, 56, 44, 6, "S", "A") + _c(13, -9, 5, "B") + _p("M-24 18L-9-4L2 10L9 3L24 18Z", "A", "none", 1, 'opacity=".5"'),
    "play": _r(-28, -21, 56, 42, 8, "S", "A") + _p("M-7-10L11 0L-7 10Z", "A", "A", 2),
    "calendar": _r(-25, -21, 50, 46, 6, "S", "A") + _p("M-25-8H25", s="A", w=2) + _p("M-13-27V-16M13-27V-16", s="A", w=3.4) + "".join(_r(x, y, 8, 7, 2, "A", "none", f'opacity="{o}"') for x, y, o in ((-17, -1, .4), (-4, -1, .4), (9, -1, 1), (-17, 11, .4), (-4, 11, .4))),
    "chat": _p("M-28-24H14V6H-12L-21 15V6H-28Z", "S", "A") + _p("M-20-14H5M-20-5H-3", s="L", w=2.6) + _p("M20-8H29V17H23V25L14 17H-4V12", "A", "A", 1.6, 'fill-opacity=".35"'),
    "pin": _p("M0 28C-13 11-20 3-20-8C-20-20-11-28 0-28S20-20 20-8C20 3 13 11 0 28Z", "S", "A") + _c(0, -8, 8, "A"),
    "star": _p("M0-27L8-9L28-7L13 6L17 26L0 16L-17 26L-13 6L-28-7L-8-9Z", "S", "A", 2) + _p("M0-27L8-9L28-7L13 6L17 26L0 16Z", "A", "none", 1, 'opacity=".28"'),
    "heart": _p("M0 25C-18 12-28 2-28-9C-28-24-8-28 0-13C8-28 28-24 28-9C28 2 18 12 0 25Z", "S", "A", 2) + _p("M-19-9C-19-14-15-17-11-17", s="A", w=2.6),
    "home": _p("M-21-3V25H21V-3", "S", "A") + _p("M-29 1L0-26L29 1", "S", "A", 3) + _r(-6, 7, 12, 18, 2, "A", "none", 'opacity=".5"'),
    "wrench": _p("M22-25C13-29 3-23 4-12L-24 16C-29 23-21 30-15 25L12-4C23-3 29-13 25-22L15-13L9-19Z", "S", "A") + _c(-19, 20, 2.4, "A"),
    "plug": _p("M-9-28V-14M9-28V-14", s="A", w=4) + _p("M-17-14H17V-2C17 9 9 13 0 13S-17 9-17-2Z", "S", "A") + _p("M0 13V20C0 28 12 28 14 22", s="A", w=3),
    "trash": _p("M-18-13L-14 27H14L18-13Z", "S", "A") + _p("M-24-15H24M-8-16V-23H8V-16", s="A", w=3) + _p("M-6-4L-5 18M6-4L5 18", s="L", w=2.4),
    "box": _r(-24, -24, 48, 48, 10, "S", "A") + _r(-12, -12, 24, 24, 5, "A", "none", 'opacity=".4"'),
}
ALIASES = {"app": "phone", "user": "person", "users": "team", "agent": "robot", "ai": "chip", "model": "chip", "db": "database",
           "email": "envelope", "mail": "envelope", "file": "document", "web": "browser", "site": "browser", "worker": "gear",
           "payment": "card", "money": "coin", "ship": "rocket", "deploy": "rocket", "git": "branch", "time": "clock", "security": "shield",
           "notification": "bell", "storage": "folder", "gateway": "api", "cdn": "globe", "test": "filter"}


def names():
    return sorted(OBJECTS)


def draw(name, colors, x, y, scale=1.0, accent=None):
    key = ALIASES.get(name, name)
    if key not in OBJECTS:
        raise ValueError(f"Unknown object {name!r}. Available: {', '.join(names())}.")
    tones = {"A": accent or colors["accent"], "B": colors["accent2"], "P": colors["panel"], "S": colors["panel2"],
             "L": colors["line"], "I": colors["ink"], "G": colors["bg"], "ok": colors["ok"], "warn": colors["warn"], "bad": colors["bad"]}
    body = re.sub(r'(fill|stroke)="(A|B|P|S|L|I|G|ok|warn|bad)"', lambda m: f'{m[1]}="{tones[m[2]]}"', OBJECTS[key])
    body = re.sub(r'\s+/>', "/>", body)
    return (f'<g transform="translate({round(x, 1):g} {round(y, 1):g}) scale({scale:g})" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round">{body}</g>')
