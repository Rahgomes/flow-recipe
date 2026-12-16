"""Scene kinds. Each one turns content into a drawing; nobody writes coordinates."""
import math
from html import escape

from . import mermaid
from .engine import Scene, SceneError, clean, text_width
from .graph import layout
from .objects import draw
from . import visuals

LEAD, REST = .7, 1.9


class Context:
    """One variant (language, mode, format) of one scene."""

    def __init__(self, spec, colors, lang, langs, tall):
        self.spec, self.c, self.lang, self.langs, self.tall = spec, colors, lang, langs, tall
        self.w = 400 if tall else 880
        self.m = 18 if tall else 28
        self.inner = self.w - 2 * self.m
        self.has_captions = False

    def t(self, value, lang=None):
        """Text in this language. A plain string serves every language."""
        if isinstance(value, dict):
            lang = lang or self.lang
            if lang not in value:
                raise SceneError(f"Missing {lang!r} in {value}.")
            return str(value[lang])
        return "" if value is None else str(value)

    def clock(self, steps, shortest=1.9):
        """Start of each step. Time follows the longest reading among all languages."""
        starts, at = [], LEAD
        pace = self.spec.get("pace")
        for step in steps:
            starts.append(at)
            says = [self.t(step.get("say"), g) for g in self.langs] if isinstance(step, dict) else [""]
            reading = max((.8 + .27 * max(len(x.split()), len(x) / 7) for x in says if x), default=0)
            at += pace or max(shortest, min(reading, 5))
        self.starts = starts
        self.has_captions = any(isinstance(s, dict) and s.get("say") for s in steps)
        return starts, at

    def scene(self, body, end):
        """Creates the scene with header and captions. Returns it with the top of the body."""
        spec, probe = self.spec, Scene(self.w, 100, 10, self.c, lang=self.lang)
        title, sub = self.t(spec["title"]), self.t(spec.get("subtitle"))
        size, lines = probe.fit(title, self.inner, 60, 22 if self.tall else 27, 750, minimum=16)
        s_size, s_lines = probe.fit(sub, self.inner, 40, 13 if self.tall else 14.5) if sub else (0, [])
        top = 20 + len(lines) * size * 1.22 + len(s_lines) * s_size * 1.35 + (16 if not sub else 24)
        foot = 78 if self.has_captions else (34 if spec.get("brand") else 22)
        s = Scene(self.w, math.ceil(top + body + foot), end + REST, self.c,
                  f'{spec["name"]}/{self.lang}/{self.c["bg"]}/{self.tall}', self.lang)
        s.steps = self.starts
        s.title, s.desc = title, self.t(spec.get("alt") or spec.get("subtitle") or spec["title"])
        y, word, flat = 20, self.t(spec.get("highlight")), " ".join(lines)
        if word and word not in flat:
            raise SceneError(f"`highlight` {word!r} is not part of the title {title!r}.")
        first = flat.find(word) if word else 0
        last, at = first + len(word), 0
        for line in lines:  # the highlight may continue on the next line
            y += size * 1.22
            i, j = (max(0, min(len(line), k - at)) for k in (first, last))
            at += len(line) + 1
            s.text(self.m, y, "\0", size, 750, extra=' letter-spacing="-.2"')
            parts = [escape(v, quote=False) for v in (line[:i], line[i:j], line[j:])]
            s.layers["front"][-1] = s.layers["front"][-1].replace(
                "\0", parts[0] + (f'<tspan fill="{self.c["accent"]}">{parts[1]}</tspan>' if parts[1] else "") + parts[2])
        for line in s_lines:
            y += s_size * 1.35 + (5 if line is s_lines[0] else 0)
            s.text(self.m, y, line, s_size, 400, self.c["sub"])
        brand = spec.get("brand")
        if brand:
            brand = {"name": brand} if isinstance(brand, str) else brand
            s.brand(brand.get("name"), brand.get("logo"))
        return s, top

    def captions(self, s, steps, starts, end):
        says = [(t, self.t(x.get("say"))) for x, t in zip(steps, starts) if isinstance(x, dict) and x.get("say")]
        if says:
            says = [(t, nxt, v) for (t, v), nxt in zip(says, [t for t, _ in says[1:]] + [end])]
            s.captions(s.h - 74, says)
            if len(starts) > 1:
                s.progress(s.h - 22)


def need(item, *keys, where="item"):
    if not isinstance(item, dict):
        raise SceneError(f"Each {where} must be an object with {', '.join(keys)}. Got {item!r}.")
    for k in keys:
        if k not in item:
            raise SceneError(f"A {where} is missing {k!r}: {item}.")
    return item


def limit(items, low, high, where):
    if not isinstance(items, list) or not low <= len(items) <= high:
        raise SceneError(f"`{where}` takes {low} to {high} entries. Split bigger stories into more scenes.")
    return items


def tone(c, value, default="accent"):
    value = value or default
    if value not in ("accent", "accent2", "ok", "warn", "bad", "muted"):
        raise SceneError(f"Unknown tone {value!r}. Use accent, accent2, ok, warn, bad or muted.")
    return c["sub" if value == "muted" else value]


def solid(c, color):
    """For filled shapes: the exact brand color instead of the one corrected for text."""
    return c["fill"] if color == c["accent"] else color


# ---------- flow ----------
def free_spots(widest, labels, paths, rect, spots):
    """A place on its own line for each label, away from nodes, other lines and other labels."""
    out, taken = [], [(a, b, a + w, b + h) for a, b, w, h in rect.values()]
    for i, label in enumerate(labels):
        if not label:
            out.append(None)
            continue
        half, options = text_width(widest[i], 11, 600) / 2 + 10, [spots[i]]
        legs = sorted(zip(paths[i], paths[i][1:]), key=lambda g: -math.dist(*g))
        options += [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for a, b in legs for f in (.5, .3, .7, .15, .85)]
        lines = [(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
                 for j, p in enumerate(paths) if j != i for a, b in zip(p, p[1:])]

        def free(p):
            box = (p[0] - half, p[1] - 13, p[0] + half, p[1] + 13)
            return not any(box[0] < r[2] + 1 and r[0] - 1 < box[2] and box[1] < r[3] + 1 and r[1] - 1 < box[3] for r in taken + lines)
        spot = next((p for p in options if p and free(p)), None)
        if spot:
            taken.append((spot[0] - half, spot[1] - 13, spot[0] + half, spot[1] + 13))
        out.append(spot)
    return out


def flow(x):
    spec, c = x.spec, x.c
    nodes, edges = spec.get("nodes"), spec.get("edges")
    if spec.get("mermaid"):
        drawn, edges = mermaid.parse(spec["mermaid"])
        extra = {v["id"]: v for v in nodes or []}  # `nodes` may add objects to a Mermaid source
        nodes = [{**v, **extra.get(v["id"], {})} for v in drawn]
    limit(nodes, 2, 14, "nodes")
    edges = [{"from": e[0], "to": e[1], **({"label": e[2]} if len(e) > 2 else {})} if isinstance(e, list) else need(e, "from", "to", where="edge")
             for e in limit(edges, 1, 24, "edges")]
    by = {need(v, "id", where="node")["id"]: v for v in nodes}
    if len(by) != len(nodes):
        raise SceneError("Two nodes share the same id.")
    for e in edges:
        for k in ("from", "to"):
            if e[k] not in by:
                raise SceneError(f"Edge {e['from']} -> {e['to']} uses an unknown node {e[k]!r}.")
        if e["from"] == e["to"]:
            raise SceneError(f"Node {e['from']!r} points to itself. Say it in a caption instead.")
    has_object = any(v.get("object") for v in nodes)
    has_note = any(v.get("note") for v in nodes) or any(v.get("set") for v in spec.get("steps") or [])
    ids, pairs = list(by), [(e["from"], e["to"]) for e in edges]
    labels = [x.t(e.get("label")) for e in edges]
    # Sizes must be the same in every language, so labels are measured in all of them.
    wide_labels = [max((x.t(e.get("label"), g) for g in x.langs), key=lambda v: text_width(v, 11, 600)) for e in edges]
    found, error = None, None
    if x.tall:
        for cross in (210, 168, 112, 96):
            beside = cross >= 160
            main = (70 if has_object or has_note else 52) if beside else (96 if has_object else 58) + (16 if has_note else 0)
            for body in range(160, 1500, 20):
                try:
                    found = layout(ids, pairs, wide_labels, (main, cross), (x.m, 0, x.inner, body), True)
                    break
                except SceneError as e:
                    error = e
                    if "side by side" in str(e):
                        break
            if found:
                break
    else:
        beside = False
        cross = (96 if has_object else 52) + (18 if has_note else 0)
        for main in (156, 144, 132, 120, 108, 98):
            for body in range(cross + 16, 620, 20):
                try:
                    found = layout(ids, pairs, wide_labels, (main, cross), (x.m, 0, x.inner, body), False)
                    break
                except SceneError as e:
                    error = e
                    if "columns" in str(e):
                        break
            if found:
                break
    if not found:
        raise error
    rect, paths, spots, rows = found
    spots = free_spots(wide_labels, labels, paths, rect, spots)
    top_y = min([v[1] for v in rect.values()] + [p[1] for q in paths for p in q])
    body = max([v[1] + v[3] for v in rect.values()] + [p[1] for q in paths for p in q]) - top_y

    steps = spec.get("steps")
    if not steps:  # default story: the flow advances one column at a time
        place = {v: i for i, r in enumerate(rows) for v in r}
        order = {}
        for a, b in pairs:
            order.setdefault((place[a], place[a] > place[b]), []).append([a, b])
        steps = [{"paths": order[k]} for k in sorted(order)]
    limit(steps, 1, 9, "steps")
    groups = spec.get("groups", [])
    pad = 26 if groups else 4
    starts, end = x.clock(steps, 1.5)
    s, top = x.scene(body + 2 * pad, end)
    dy = top + pad - top_y
    rect = {k: (a, b + dy, w, h) for k, (a, b, w, h) in rect.items()}
    paths = [[(a, b + dy) for a, b in p] for p in paths]

    for g in groups:
        members = need(g, "nodes", "label", where="group")["nodes"]
        boxes = [rect[v] for v in members if v in rect]
        if len(boxes) != len(members):
            raise SceneError(f"Group {g['label']!r} lists an unknown node.")
        a, b = min(r[0] for r in boxes) - 12, min(r[1] for r in boxes) - 24
        w, h = max(r[0] + r[2] for r in boxes) + 12 - a, max(r[1] + r[3] for r in boxes) + 12 - b
        for v, r in rect.items():
            if v not in members and r[0] < a + w and r[0] + r[2] > a and r[1] < b + h and r[1] + r[3] > b:
                raise SceneError(f"Group {x.t(g['label'])!r} would also cover {v!r}. Reorder the nodes or drop the group.")
        s.rect(a, b, w, h, c["panel"], c["accent2"], 16, 1.2, ' stroke-dasharray="3 5" fill-opacity=".45"', "back")
        s.box(a + 14, b + 3, w - 28, 18, x.t(g["label"]), 11.5, 650, c["accent2"])
    line = {}
    for i, (e, p) in enumerate(zip(edges, paths)):
        line.setdefault((e["from"], e["to"]), i)
        s.connector(p, dashed=bool(e.get("dashed")))

    arrive, traced, notes = {}, {}, {v: [(0, x.t(item.get("note")))] for v, item in by.items()}
    for step, t0, t1 in zip(steps, starts, starts[1:] + [end]):
        routes = step.get("paths") or ([step["path"]] if step.get("path") else [])
        color = tone(c, step.get("tone"))
        last = t0
        for route in routes:
            legs = []
            for a, b in zip(route, route[1:]):
                if (a, b) in line:
                    legs.append((line[a, b], paths[line[a, b]], b))
                elif (b, a) in line:
                    legs.append((line[b, a], paths[line[b, a]][::-1], b))
                else:
                    raise SceneError(f"A step goes from {a!r} to {b!r}, but there is no line between them.")
            if not legs:
                raise SceneError("A step path needs at least two nodes.")
            points = [p for _, leg, _ in legs for p in leg]
            total = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
            travel = min((t1 - t0) * .72, max(.7, total / 260))
            arrive.setdefault(route[0], []).append((t0, None))
            done, previous = 0, None
            for i, leg, b in legs:
                if previous:
                    done += math.dist(previous, leg[0])
                go = t0 + travel * done / total
                done += sum(math.dist(p, q) for p, q in zip(leg, leg[1:]))
                there = t0 + travel * done / total
                previous = leg[-1]
                if i not in traced:
                    traced[i] = True
                    s.trace(leg, go, there, solid(c, color), arrow=leg is paths[i])
                arrive.setdefault(b, []).append((there, color))
                last = max(last, there)
            s.packet(points, t0, t0 + travel, solid(c, color), carry=step.get("carry"))
        for v, value in step.get("set", {}).items():
            if v not in rect:
                raise SceneError(f"`set` uses an unknown node {v!r}.")
            notes[v].append((max([t for t, _ in arrive.get(v, []) if t >= t0] or [last]) + .1, x.t(value)))
            arrive.setdefault(v, []).append((notes[v][-1][0], None))
        for v, kind in step.get("mark", {}).items():
            if v not in rect:
                raise SceneError(f"`mark` uses an unknown node {v!r}.")
            arrive.setdefault(v, []).append((last, None))
            step.setdefault("_marks", {})[v] = (kind, last + .1)
    for v, (a, b, w, h) in rect.items():
        item, times = by[v], arrive.get(v, [])
        s.where = f"node {v!r}"
        style = s.lit(min(t for t, _ in times)) if times else ""
        # An opaque base hides the line and the packet under a node that is still dim.
        s.rect(a, b, w, h, c["bg"], r=14)
        with s.group(style):
            s.card(a, b, w, h)
            label, obj = x.t(item.get("label", v)), item.get("object")
            note = any(value for _, value in notes[v])

            def write_notes(*box, **more):
                """The note of the node now, replaced when a step says so. The still frame keeps the last."""
                told = notes[v]
                for i, (since, value) in enumerate(told):
                    if not value:
                        continue
                    final = i == len(told) - 1
                    if len(told) == 1:
                        s.box(*box, value, 11.5, 400, c["sub"], **more)
                        continue
                    if i:
                        look = s.shown(since, None if final else told[i + 1][0])
                    else:
                        gone = told[1][0]
                        look = s.keyframes([(0, "opacity:1"), (gone - .25, "opacity:1"), (gone, "opacity:0"), (s.dur - .3, "opacity:0"), (s.dur, "opacity:1")])
                    with s.group(look, still=final):
                        s.box(*box, value, 11.5, 600 if i else 400, c["ink"] if i else c["sub"], **more)
            if beside:
                left = a + (62 if obj else 12)
                if obj:
                    s.add(draw(obj, c, a + 33, b + h / 2, .66))
                right = a + w - 10 - left
                s.box(left, b + 6, right, (h - 12) * (.56 if note else 1), label, 14, 650, valign="bottom" if note else "middle")
                if note:
                    write_notes(left, b + 6 + (h - 12) * .56, right, (h - 12) * .44, valign="top")
            else:
                y = b + 8
                if obj:
                    s.add(draw(obj, c, a + w / 2, b + 34, .76))
                    y = b + 60
                room = b + h - 5 - y - (18 if has_note else 0)
                s.box(a + 7, y, w - 14, room, label, 13.5, 650, align="middle")
                if note:
                    write_notes(a + 7, b + h - 23, w - 14, 17, align="middle")
        hits = [(t, k) for t, k in times if k]
        if hits:
            s.ping(a, b, w, h, [t for t, _ in hits], hits[0][1])
    for e, label, spot in zip(edges, labels, spots):
        if label and spot is None:
            s.problems.append(f"the label {label!r} ({e['from']} to {e['to']}) has no free place in the {'tall' if x.tall else 'wide'} format. Say it in a caption")
        elif label:
            s.pill(spot[0], spot[1] + dy, label, c["sub"], 11)
    for step in steps:
        for v, (kind, t) in step.pop("_marks", {}).items():
            a, b, w, h = rect[v]
            s.badge(a + w - 4, b + 4, kind, t)
    s.where = ""
    x.captions(s, steps, starts, end)
    return s


# ---------- sequence ----------
def sequence(x):
    spec, c = x.spec, x.c
    actors = limit(spec.get("actors"), 2, 3 if x.tall else 5, "actors")
    messages = limit(spec.get("messages"), 1, 10, "messages")
    has_object = any(a.get("object") for a in actors)
    head, row = 84 if has_object else 46, 46 if x.tall else 42
    starts, end = x.clock(messages, 1.35)
    s, top = x.scene(head + 18 + row * len(messages) + 16, end)
    gap = 10 if x.tall else 22
    w = min((x.inner - gap * (len(actors) - 1)) / len(actors), 170)
    span = (x.inner - w) / (len(actors) - 1)
    col = {need(a, "id", where="actor")["id"]: x.m + w / 2 + i * span for i, a in enumerate(actors)}
    bottom = top + head + 18 + row * len(messages)
    for a in actors:
        cx = col[a["id"]]
        s.add(f'<path d="M{cx:.1f} {top + head}V{bottom:.1f}" stroke="{c["line"]}" stroke-width="1.6" stroke-dasharray="3 6"/>', "back")
        s.card(cx - w / 2, top, w, head)
        if a.get("object"):
            s.add(draw(a["object"], c, cx, top + 32, .72))
        s.box(cx - w / 2 + 6, top + (58 if has_object else 4), w - 12, head - (62 if has_object else 8), x.t(a.get("label", a["id"])), 13.5, 650, align="middle")
    for i, (m, t) in enumerate(zip(messages, starts)):
        for k in ("from", "to"):
            if need(m, "from", "to", "text", where="message")[k] not in col:
                raise SceneError(f"Message {m['text']!r} uses an unknown actor {m[k]!r}.")
        y, a, b = top + head + 18 + row * (i + 1) - 12, col[m["from"]], col[m["to"]]
        color, text = tone(c, m.get("tone")), x.t(m["text"])
        style = s.lit(t)
        if a == b:
            side = -1 if a > x.w - 200 and a > x.w / 2 else 1
            with s.group(style):
                s.connector([(a, y - 16), (a + 26 * side, y - 16), (a + 26 * side, y), (a + 3 * side, y)], color, layer="front")
                room = (x.w - x.m - a - 40) if side == 1 else a - x.m - 40
                s.box(a + 36 if side == 1 else a - 36 - room, y - 24, room, 32, text, 12.5, 600, align="start" if side == 1 else "end")
            continue
        way = 1 if b > a else -1
        points = [(a + 3 * way, y), (b - 3 * way, y)]
        with s.group(style):
            s.connector(points, color, dashed=bool(m.get("dashed")), layer="front")
            size, lines = s.fit(text, abs(b - a) - 18, 17, 12.5, 600, minimum=10.5) if abs(b - a) < 170 else s.fit(text, abs(b - a) - 18, 17, 12.5, 600)
            width = text_width(lines[0], size, 600) + 12
            s.rect((a + b) / 2 - width / 2, y - 23, width, 18, c["bg"], r=5, extra=' opacity=".86"')
            s.box((a + b) / 2 - (abs(b - a) - 18) / 2, y - 23, abs(b - a) - 18, 18, lines[0], size, 600, align="middle")
        s.packet(points, t, t + .75, color, "front")
        if m.get("mark"):
            s.badge(b + 14 * way, y, m["mark"], t + .8)
    x.captions(s, messages, starts, end)
    return s


# ---------- compare ----------
def compare(x):
    spec, c = x.spec, x.c
    sides = limit(spec.get("sides"), 2, 2, "sides")
    many = lambda v: v if isinstance(v, list) else [v] if v else []  # noqa: E731
    parts = []
    for v in sides:
        need(v, "title", where="side")
        own = dict(visual=many(v.get("visual")), items=v.get("items", []), measure=many(v.get("measure")))
        if not any(own.values()):
            raise SceneError(f"The side {x.t(v['title'])!r} needs items, a measure or a visual.")
        if len(own["visual"]) > 2 or len(own["items"]) > 6 or len(own["measure"]) > 3:
            raise SceneError("A side takes up to 2 visuals, 6 items and 3 measures.")
        parts.append(own)
    w = x.inner if x.tall else (x.inner - 24) / 2
    row, title_h = 38, 66
    # Side by side, both columns share the same rows; stacked, each one has its own height.
    together = [parts] * 2 if not x.tall else [[parts[0]], [parts[1]]]
    visual_h = [[max((visuals.height(p["visual"][k]) + 12 for p in group if len(p["visual"]) > k), default=0) for k in range(2)] for group in together]
    items_n = [max(len(p["items"]) for p in group) for group in together]
    measures = [max(len(p["measure"]) for p in group) for group in together]
    heights = [title_h + sum(visual_h[i]) + row * items_n[i] + 56 * measures[i] + 8 for i in (0, 1)]
    beats = [{"say": v.get("say")} for v in sides]
    starts, end = x.clock(beats, max(1 + .5 * len(p["items"]) + .7 * len(p["measure"]) + 1.6 * len(p["visual"]) for p in parts))
    s, top = x.scene(sum(heights) + 20 if x.tall else heights[0], end)
    biggest = [max((need(p["measure"][k], "label", "value", "amount", where="measure")["amount"] for p in parts if len(p["measure"]) > k), default=0) for k in range(3)]
    for i, (v, own, t) in enumerate(zip(sides, parts, starts)):
        a = x.m if x.tall else x.m + i * (w + 24)
        b = top + (i * (heights[0] + 20) if x.tall else 0)
        color, s.where = tone(c, v.get("tone"), ("muted", "accent")[i]), f"side {i + 1}"
        paint = solid(c, color)
        s.card(a, b, w, heights[i], paint, 16)
        with s.group(s.lit(t) if i else ""):
            left = a + 18
            if v.get("object"):
                s.add(draw(v["object"], c, a + 40, b + 36, .74, color))
                left = a + 74
            if v.get("tag"):
                tag = x.t(v["tag"]).upper()
                tw = text_width(tag, 11.5, 750) + 20
                s.rect(left, b + 24, tw, 24, paint if i else c["panel2"], None if i else c["line"], 12)
                s.box(left, b + 24, tw, 24, tag, 11.5, 750, (c["on_fill"] if paint == c["fill"] else c["bg"]) if i else c["ink"], "middle", minimum=10.5)
                left += tw + 12
            s.box(left, b + 13, a + w - 16 - left, 46, x.t(v["title"]), 18, 700)
        y, at = b + title_h, t + .3
        for k, item in enumerate(own["visual"]):
            visuals.render(s, x, item, a + 16, y, w - 32, at, color, paint)
            y, at = y + visual_h[i][k], at + 1.2
        y = b + title_h + sum(visual_h[i])
        mark = v.get("mark", "bad" if i == 0 else "ok")
        glyph = {"bad": "M-4-4L4 4M4-4L-4 4", "ok": "M-5 0L-1 4L5.5-4", "dot": "M0 0V.1"}.get(mark)
        if not glyph:
            raise SceneError("`mark` of a side is ok, bad or dot.")
        for j, item in enumerate(own["items"]):
            s.where = f"side {i + 1}, item {j + 1}"
            with s.group(s.lit(at)):
                s.rect(a + 14, y, w - 28, row - 7, c["panel2"], r=9)
                s.add(f'<path d="{glyph}" transform="translate({a + 31:.1f} {y + 15.5:.1f})" fill="none" stroke="{color}" stroke-width="{5 if mark == "dot" else 2.2}" stroke-linecap="round" stroke-linejoin="round"/>')
                s.box(a + 48, y, w - 74, row - 7, x.t(item), 13, 500)
            y, at = y + row, at + .5
        y = b + title_h + sum(visual_h[i]) + row * items_n[i] + 4
        for k, m in enumerate(own["measure"]):
            s.where = f"side {i + 1}, measure {k + 1}"
            s.box(a + 20, y, (w - 40) * .5, 22, x.t(m["label"]), 12.5, 500, c["sub"])
            s.box(a + 20 + (w - 40) * .5, y, (w - 40) * .5, 22, x.t(m["value"]), 16, 750, color, "end", minimum=12)
            s.rect(a + 20, y + 27, w - 40, 10, c["panel2"], c["line"], 5, 1)
            part = max(.02, m["amount"] / biggest[k]) if biggest[k] else .02
            s.add(f'<g transform="translate({a + 20:.1f} {y + 27:.1f})"><rect width="{(w - 40) * part:.1f}" height="10" rx="5" fill="{paint}" style="{s.grow(at, at + .9)}"/></g>')
            y, at = y + 56, at + .6
    s.where = ""
    x.captions(s, beats, starts, end)
    return s


# ---------- timeline ----------
def timeline(x):
    spec, c = x.spec, x.c
    items = limit(spec.get("items"), 2, 8 if x.tall else 6, "items")
    starts, end = x.clock(items, 1.5)
    count = len(items)
    has_text = any(v.get("text") for v in items)
    has_object = any(v.get("object") for v in items)
    if x.tall:
        row = 96 if has_text else 70
        s, top = x.scene(row * count, end)
        rail = x.m + 26
        points = [(rail, top + row / 2 - 5 + i * row) for i in range(count)]
    else:
        gap = 14
        w = (x.inner - gap * (count - 1)) / count
        card = (54 if has_object else 8) + 44 + (64 if has_text else 0)
        s, top = x.scene(66 + card, end)
        points = [(x.m + w / 2 + i * (w + gap), top + 42) for i in range(count)]
    first, last = points[0], points[-1]
    s.add(f'<path d="M{first[0]:.1f} {first[1]:.1f}L{last[0]:.1f} {last[1]:.1f}" stroke="{c["line"]}" stroke-width="4" stroke-linecap="round"/>', "back")
    for i, (v, t, (px, py)) in enumerate(zip(items, starts, points)):
        need(v, "when", "title", where="timeline item")
        color = tone(c, v.get("tone"))
        if i:
            s.trace([points[i - 1], (px, py)], t - .55, t, c["accent"], "back")
        s.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="2"/>')
        with s.group(s.lit(t)):
            s.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="{c["bg"]}" stroke="{color}" stroke-width="3"/><circle cx="{px:.1f}" cy="{py:.1f}" r="3.6" fill="{color}"/>')
            if x.tall:
                a, h = x.m + 52, row - 12
                b = py - h / 2
                s.card(a, b, x.inner - 52, h)
                room = x.inner - 52 - (74 if v.get("object") else 24)
                s.box(a + 12, b + 7, room, 17, x.t(v["when"]), 12, 700, color)
                s.box(a + 12, b + 24, room, 22 if v.get("text") else 24, x.t(v["title"]), 14.5, 700)
                if v.get("text"):
                    s.box(a + 12, b + 45, room, h - 50, x.t(v["text"]), 12, 400, c["sub"], valign="top")
                if v.get("object"):
                    s.add(draw(v["object"], c, a + x.inner - 52 - 34, b + h / 2, .68, color))
            else:
                a, b = px - w / 2, top + 64
                s.box(a, top + 4, w, 22, x.t(v["when"]), 13, 700, color, "middle")
                s.card(a, b, w, card)
                y = b + 8
                if has_object:
                    if v.get("object"):
                        s.add(draw(v["object"], c, px, b + 34, .72, color))
                    y = b + 58
                s.box(a + 8, y, w - 16, 38, x.t(v["title"]), 14, 700, align="middle")
                if v.get("text"):
                    s.box(a + 9, y + 40, w - 18, 60, x.t(v["text"]), 12, 400, c["sub"], "middle", valign="top")
    x.captions(s, items, starts, end)
    return s


# ---------- stats ----------
def stats(x):
    spec, c = x.spec, x.c
    items = limit(spec.get("items"), 1, 8, "items")
    cols = min(2 if x.tall else (len(items) if len(items) <= 4 else 3 if len(items) in (5, 6) else 4), len(items))
    rows = math.ceil(len(items) / cols)
    starts, end = x.clock(items, .9)
    has_note, has_bar = any(v.get("note") for v in items), any("bar" in v or "was" in v for v in items)
    has_object = any(v.get("object") for v in items)
    gap = 14
    w, h = (x.inner - gap * (cols - 1)) / cols, 100 + (22 if has_note else 0) + (24 if has_bar else 0) + (36 if has_object and x.tall else 0)
    s, top = x.scene(h * rows + gap * (rows - 1), end)
    for i, (v, t) in enumerate(zip(items, starts)):
        need(v, "value", "label", where="stat")
        a, b = x.m + (i % cols) * (w + gap), top + (i // cols) * (h + gap)
        color = tone(c, v.get("tone"))
        s.card(a, b, w, h, color, 16)
        with s.group(s.lit(t)):
            y = b
            if has_object and x.tall:
                if v.get("object"):
                    s.add(draw(v["object"], c, a + 34, b + 32, .6, color))
                y += 40
            elif v.get("object"):
                s.add(draw(v["object"], c, a + w - 36, b + 38, .66, color))
            s.box(a + 16, y + 14, w - 32 - (48 if has_object and not x.tall else 0), 44, x.t(v["value"]), 34, 800, color, minimum=16)
            s.box(a + 16, y + 58, w - 32, 34, x.t(v["label"]), 13.5, 600)
            if v.get("note"):
                s.box(a + 16, y + 92, w - 32, 20, x.t(v["note"]), 11.5, 400, c["sub"])
        if "bar" in v:
            for k in ("bar", "was"):
                if k in v and not 0 <= v[k] <= 1:
                    raise SceneError(f"`{k}` goes from 0 to 1. Got {v[k]}.")
            y = b + h - 24
            s.rect(a + 16, y, w - 32, 9, c["panel2"], c["line"], 4.5, 1)
            s.add(f'<g transform="translate({a + 16:.1f} {y:.1f})"><rect width="{(w - 32) * v["bar"]:.1f}" height="9" rx="4.5" fill="{color}" style="{s.grow(t + .2, t + 1.2)}"/></g>')
            if "was" in v:
                px = a + 16 + (w - 32) * v["was"]
                s.add(f'<path d="M{px:.1f} {y - 5}V{y + 14}" stroke="{c["ink"]}" stroke-width="2" stroke-dasharray="3 2.5"/>')
    x.captions(s, items, starts, end)
    return s


# ---------- cycle ----------
def cycle(x):
    spec, c = x.spec, x.c
    items = limit(spec.get("items"), 3, 6, "items")
    starts, end = x.clock(items, 1.7)
    count, radius, size = len(items), 118, 62
    ring = 2 * radius + size + 16
    row = 62 if x.tall else max(54, (ring - 6) / count)
    list_h = row * count
    s, top = x.scene(ring + 14 + list_h if x.tall else max(ring, list_h), end)
    cx = x.w / 2 if x.tall else x.m + ring / 2 + 14
    cy = top + (ring if x.tall else max(ring, list_h)) / 2
    s.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius}" fill="none" stroke="{c["line"]}" stroke-width="2.4" stroke-dasharray="3 7"/>', "back")
    s.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius - 44}" fill="{c["panel"]}" stroke="{c["line"]}" opacity=".8"/>', "back")
    if spec.get("center"):
        s.box(cx - 56, cy - 40, 112, 80, x.t(spec["center"]), 16, 700, align="middle")
    turn = 360 / count
    frames = [(0, "transform:rotate(0deg)")]
    for i, t in enumerate(starts):
        after = starts[i + 1] if i + 1 < count else end
        frames += [(after - .75, f"transform:rotate({turn * i:g}deg)"), (after, f"transform:rotate({turn * (i + 1):g}deg)")]
    frames.append((s.dur, "transform:rotate(360deg)"))
    s.add(f'<g transform="translate({cx:.1f} {cy:.1f})"><g class="{s.uid}x" opacity="0" style="{s.keyframes([(a, b + ";opacity:1") for a, b in frames], "ease-in-out")}">'
          f'<path d="M-26-{radius - 3.5}Q-12-{radius + 3} 0-{radius + 5}V-{radius - 5}Q-12-{radius + 1} -26-{radius - 3.5}Z" fill="{c["accent"]}" opacity=".45"/>'
          f'<circle cy="-{radius}" r="10" fill="{c["accent"]}" opacity=".2"/><circle cy="-{radius}" r="5.4" fill="{c["accent"]}"/></g></g>', "moving")
    for i, (v, t) in enumerate(zip(items, starts)):
        need(v, "title", where="cycle item")
        ang = math.radians(turn * i - 90)
        a, b = cx + radius * math.cos(ang), cy + radius * math.sin(ang)
        s.rect(a - size / 2, b - size / 2, size, size, c["bg"], r=18)
        with s.group(s.lit(t) if i else ""):
            s.card(a - size / 2, b - size / 2, size, size, r=18)
            if v.get("object"):
                s.add(draw(v["object"], c, a, b, .72))
            else:
                s.box(a - 28, b - 28, 56, 56, str(i + 1), 24, 800, c["accent"], "middle")
        s.ping(a - size / 2, b - size / 2, size, size, [t], r=18)
        lx, lw = (x.m, x.inner) if x.tall else (x.m + ring + 46, x.inner - ring - 46)
        ly = top + ring + 14 + i * row if x.tall else cy - list_h / 2 + i * row
        with s.group(s.lit(t) if i else ""):
            s.rect(lx, ly + 3, lw, row - 8, c["panel"], c["line"], 12)
            s.add(f'<circle cx="{lx + 24:.1f}" cy="{ly + row / 2 - 1:.1f}" r="12" fill="{c["fill"]}"/>')
            s.box(lx + 12, ly + row / 2 - 13, 24, 24, str(i + 1), 13, 800, c["on_fill"], "middle")
            text = x.t(v.get("text"))
            s.box(lx + 48, ly + 5, lw - 60, (row - 12) * (.46 if text else 1), x.t(v["title"]), 14.5, 700, valign="bottom" if text else "middle")
            if text:
                s.box(lx + 48, ly + 5 + (row - 12) * .48, lw - 60, (row - 12) * .52, text, 12, 400, c["sub"], valign="top")
    x.captions(s, items, starts, end)
    return s


# ---------- story ----------
def story(x):
    spec, c = x.spec, x.c
    panels = limit(spec.get("panels"), 2, 5, "panels")
    starts, end = x.clock(panels, 2.4)
    chips = max(len(v.get("chips", [])) for v in panels)
    drawn = max((visuals.height(v["visual"]) for v in panels if v.get("visual")), default=0)
    if any(v.get("visual") and v.get("chips") for v in panels):
        raise SceneError("A panel takes chips or a visual, not both.")
    h, gap = (136 + max(46 * chips, drawn + 8 if drawn else 0) if x.tall else max(138, drawn + 24)), 20
    s, top = x.scene(len(panels) * (h + gap) - gap, end)
    side = 92 if x.tall else 150
    tones = ("accent", "accent2", "ok", "accent", "accent2")
    for i, (v, t) in enumerate(zip(panels, starts)):
        need(v, "title", where="panel")
        color, a, b = tone(c, v.get("tone"), tones[i]), x.m, top + i * (h + gap)
        s.card(a, b, x.inner, h, color, 18)
        if i:
            px = a + side / 2
            s.connector([(px, b - gap), (px, b - 2)], c["line"], layer="back")
            s.packet([(px, b - gap - 4), (px, b - 1)], t - .5, t - .05, color, "front")
        with s.group(s.lit(t) if i else ""):
            well = h if not x.tall else 130
            s.where = f"panel {i + 1}"
            s.rect(a + 8, b + 8, side - 16, well - 16, c["bg"], c["line"], 12)
            s.add(f'<ellipse cx="{a + side / 2}" cy="{b + well / 2 + (46 if not x.tall else 34)}" rx="{side * .27:.0f}" ry="5" fill="#000" opacity=".2"/>')
            s.add(draw(v.get("object", "box"), c, a + side / 2, b + well / 2 - 1, 1.5 if not x.tall else 1.05, color))
            left = a + side + 12
            split = (chips or drawn) and not x.tall
            width = (x.inner - side - 24) * (.5 if split else 1) - (12 if split else 0)
            tag = x.t(v.get("tag"))
            s.box(left, b + 14, width, 16, f"{i + 1}  {tag}" if tag else str(i + 1), 12, 750, color)
            text = x.t(v.get("text"))
            room = well - 46
            s.box(left, b + 32, width, room * (.4 if text else 1), x.t(v["title"]), 18 if not x.tall else 16, 700, valign="middle" if text else "top")
            if text:
                s.box(left, b + 32 + room * .42, width, room * .58, text, 13, 400, c["sub"], valign="top")
        if v.get("visual"):
            if x.tall:
                place = (a + 10, b + well + 2, x.inner - 20)
            else:
                place = (a + side + 24 + (x.inner - side - 24) * .5, b + (h - visuals.height(v["visual"])) / 2, (x.inner - side - 24) * .5 - 14)
            visuals.render(s, x, v["visual"], *place, t + .4, color, solid(c, color))
        own = v.get("chips", [])
        for j, chip in enumerate(own):
            if x.tall:
                cxp, cyp, cw, ch = a + 10, b + well + 2 + j * 46, x.inner - 20, 40
            else:
                ch = min(46, (h - 24 - 8 * (len(own) - 1)) / len(own))
                cxp, cw = a + side + 24 + (x.inner - side - 24) * .5, (x.inner - side - 24) * .5 - 14
                cyp = b + (h - ch * len(own) - 8 * (len(own) - 1)) / 2 + j * (ch + 8)
            with s.group(s.lit(t + .5 + j * .45)):
                s.rect(cxp, cyp, cw, ch, c["panel2"], c["line"], 10)
                s.rect(cxp, cyp + 9, 3, ch - 18, color, r=1.5)
                chip = {"label": chip} if isinstance(chip, str) else chip
                if chip.get("code"):
                    s.box(cxp + 14, cyp + 3, cw - 24, ch * .42, x.t(chip["label"]), 11.5, 500, c["sub"])
                    s.box(cxp + 14, cyp + 2 + ch * .42, cw - 24, ch * .5, x.t(chip["code"]), 13, 600, mono=True)
                else:
                    s.box(cxp + 14, cyp + 2, cw - 24, ch - 4, x.t(need(chip, "label", where="chip")["label"]), 13, 600)
    x.captions(s, panels, starts, end)
    return s


# ---------- terminal ----------
def terminal(x):
    spec, c = x.spec, x.c
    lines = limit(spec.get("lines"), 1, 8, "lines")
    size = 12 if x.tall else 14
    step = size * 1.75
    outs = []
    for v in lines:
        out = need(v, "cmd", where="line").get("out", [])
        outs.append([out] if isinstance(out, (str, dict)) else out)
    starts, end = x.clock(lines, 2.0)
    rows = sum(1 + len(o) for o in outs)
    s, top = x.scene(56 + rows * step + 8 * len(lines), end)
    a, h = x.m, 56 + rows * step + 8 * len(lines)
    s.card(a, top, x.inner, h, r=14)
    s.add(f'<path d="M{a} {top + 32}H{a + x.inner}" stroke="{c["line"]}"/>')
    for i, k in enumerate(("bad", "warn", "ok")):
        s.add(f'<circle cx="{a + 20 + i * 17}" cy="{top + 16}" r="5" fill="{c[k]}"/>')
    s.box(a + 80, top + 4, x.inner - 160, 24, x.t(spec.get("window", "terminal")), 12, 600, c["sub"], "middle")
    prompt = x.t(spec.get("prompt", "$"))
    left, y = a + 18, top + 46
    for v, out, t in zip(lines, outs, starts):
        cmd = x.t(v["cmd"])
        turn = s.group(s.shown(t - .3) if v is not lines[0] else "")
        turn.__enter__()
        s.text(left, y + size, prompt, size, 700, c["accent"], mono=True)
        px = left + text_width(prompt + " ", size, mono=True)
        width = text_width(cmd, size, mono=True)
        if px + width > a + x.inner - 12:
            raise SceneError(f"Command too long for the {'tall' if x.tall else 'wide'} format ({len(cmd)} characters): {cmd!r}.")
        # Typed on screen: a cover slides away one character at a time.
        stop = t + min(.9, .045 * len(cmd))
        s.text(px, y + size, cmd, size, 600, mono=True, extra=f' textLength="{width:.1f}"')
        s.defs.append(f'<clipPath id="{s.uid}c{len(s.defs)}"><rect x="{px:.1f}" y="{y - 2:.1f}" width="{a + x.inner - px - 4:.1f}" height="{size * 1.6:.1f}"/></clipPath>')
        clip = f"{s.uid}c{len(s.defs) - 1}"
        slide = [(0, "opacity:1;transform:translateX(0)"), (t, f"opacity:1;transform:translateX(0);animation-timing-function:steps({max(1, len(cmd))},end)"),
                 (stop, f"opacity:1;transform:translateX({width:.1f}px)"), (stop + .3, f"opacity:0;transform:translateX({width:.1f}px)"),
                 (s.dur - .3, f"opacity:0;transform:translateX({width:.1f}px)"), (s.dur, "opacity:1;transform:translateX(0)")]
        s.add(f'<g clip-path="url(#{clip})"><g class="{s.uid}x" opacity="0" style="{s.keyframes(slide, "linear")}"><rect x="{px:.1f}" y="{y - 2:.1f}" width="{width + 12:.1f}" '
              f'height="{size * 1.6:.1f}" fill="{c["panel"]}"/><rect x="{px:.1f}" y="{y + 1:.1f}" width="8" height="{size * 1.2:.1f}" fill="{c["accent"]}"/></g></g>')
        turn.__exit__()
        y += step
        if out:
            with s.group(s.shown(stop + .2)):
                for item in out:
                    item = item if isinstance(item, dict) and "text" in item else {"text": item}
                    value = x.t(item["text"])
                    s.box(left, y, x.inner - 34, step, value, size, 400, c[item["tone"]] if item.get("tone") in ("ok", "warn", "bad", "accent") else c["sub"], mono=True, minimum=10.5)
                    y += step
        y += 8
    x.captions(s, lines, starts, end)
    return s


KINDS = {"flow": flow, "sequence": sequence, "compare": compare, "timeline": timeline, "stats": stats,
         "cycle": cycle, "story": story, "terminal": terminal}
