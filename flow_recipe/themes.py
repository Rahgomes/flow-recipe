"""Palettes. One or two brand colors become a full dark and light theme.

Every text color is moved to the nearest lightness that reaches 4.5:1 on the surface it sits on,
so a brand color that is too pale or too dark still gives a readable scene.
"""
import colorsys

PRESETS = {
    "ocean": ("#38bdf8", "#818cf8"),
    "violet": ("#a78bfa", "#f472b6"),
    "forest": ("#34d399", "#a3e635"),
    "ember": ("#fb923c", "#f43f5e"),
    "gold": ("#fbbf24", "#fb7185"),
    "mono": ("#94a3b8", "#cbd5e1"),
}
TOKENS = ("bg", "bg2", "panel", "panel2", "line", "ink", "sub", "accent", "accent2", "ok", "warn", "bad", "fill", "on_fill")


def _rgb(color):
    c = color.lstrip("#")
    if len(c) == 3:
        c = "".join(x * 2 for x in c)
    if len(c) != 6:
        raise ValueError(f"Color must look like #rrggbb, got {color!r}.")
    try:
        return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        raise ValueError(f"Color must look like #rrggbb, got {color!r}.") from None


def _hex(rgb):
    return "#" + "".join(f"{round(max(0, min(1, v)) * 255):02x}" for v in rgb)


def _hsl(h, s, l):
    return _hex(colorsys.hls_to_rgb(h, l, s))


def luminance(color):
    v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in _rgb(color)]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    x, y = sorted((luminance(a), luminance(b)), reverse=True)
    return (x + .05) / (y + .05)


def readable(color, surfaces, ratio=4.5):
    """Nearest lightness of `color` that reaches `ratio` on every surface."""
    h, l, s = colorsys.rgb_to_hls(*_rgb(color))
    for step in range(101):
        for sign in (1, -1):
            candidate = _hsl(h, s, max(0, min(1, l + sign * step / 100)))
            if all(contrast(candidate, b) >= ratio for b in surfaces):
                return candidate
    raise ValueError(f"No readable variant of {color} on {surfaces}.")


def palette(theme, mode):
    """theme: preset name, '#rrggbb', or {'accent', 'accent2', 'dark': {token: color}, 'light': {...}}."""
    custom = {}
    if isinstance(theme, dict):
        unknown = set(theme) - {"accent", "accent2", "dark", "light", "base"}
        if unknown:
            raise ValueError(f"Unknown theme keys: {sorted(unknown)}.")
        base = PRESETS[theme.get("base", "ocean")]
        accent = theme.get("accent", base[0])
        accent2 = theme.get("accent2", accent if "accent" in theme else base[1])
        custom = theme.get(mode, {})
        if set(custom) - set(TOKENS):
            raise ValueError(f"Unknown color tokens: {sorted(set(custom) - set(TOKENS))}. Use {TOKENS}.")
    elif theme in PRESETS:
        accent, accent2 = PRESETS[theme]
    elif str(theme).startswith("#"):
        accent = accent2 = theme
    else:
        raise ValueError(f"Unknown theme {theme!r}. Presets: {', '.join(PRESETS)}; or a #rrggbb color.")
    h, _, s = colorsys.rgb_to_hls(*_rgb(accent))
    h2 = colorsys.rgb_to_hls(*_rgb(accent2))[0]
    k = min(1, s * 1.4)  # a gray brand keeps gray neutrals
    if mode == "dark":
        p = dict(bg=_hsl(h, .26 * k, .055), bg2=_hsl(h2, .26 * k, .10), panel=_hsl(h, .19 * k, .125),
                 panel2=_hsl(h, .18 * k, .18), line=_hsl(h, .16 * k, .32), ink=_hsl(h, .3 * k, .97),
                 sub=_hsl(h, .12 * k, .75))
        status = dict(ok="#4ade80", warn="#fbbf24", bad="#fb7185")
    else:
        p = dict(bg=_hsl(h, .5 * k, .985), bg2=_hsl(h2, .6 * k, .945), panel="#ffffff",
                 panel2=_hsl(h, .5 * k, .955), line=_hsl(h, .28 * k, .80), ink=_hsl(h, .4 * k, .12),
                 sub=_hsl(h, .18 * k, .34))
        status = dict(ok="#15803d", warn="#a16207", bad="#be123c")
    p.update(status, accent=accent, accent2=accent2)
    p.update(custom)
    surfaces = [p["bg"], p["bg2"], p["panel"], p["panel2"]]
    for token in ("ink", "sub", "accent", "accent2", "ok", "warn", "bad"):
        p[token] = readable(p[token], surfaces)
    # Text needs the corrected accent; filled shapes keep the exact brand color when it is visible.
    if "fill" not in custom:
        p["fill"] = _hex(_rgb(accent)) if min(contrast(accent, b) for b in surfaces) >= 2.5 else p["accent"]
    if "on_fill" not in custom:
        p["on_fill"] = max(("#ffffff", "#000000"), key=lambda c: contrast(c, p["fill"]))
    return p
