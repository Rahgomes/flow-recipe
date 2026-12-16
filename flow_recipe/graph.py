"""Layered layout for flows. Lines, labels and packets all come from the same points."""
from collections import defaultdict

from .engine import SceneError, clean, text_width


def _back_edges(ids, edges):
    out, color, back = defaultdict(list), {}, set()
    for i, (a, b) in enumerate(edges):
        out[a].append((b, i))

    def visit(v):
        color[v] = 1
        for b, i in out[v]:
            if color.get(b) == 1:
                back.add(i)
            elif b not in color:
                visit(b)
        color[v] = 2
    for v in ids:
        if v not in color:
            visit(v)
    return back


def layout(ids, edges, labels, size, area, tall):
    """size = (main, cross) of a node; area = (x, y, w, h).

    Returns ({id: (x, y, w, h)}, [points per edge], [label position per edge], layers).
    """
    back = _back_edges(ids, edges)
    down = [(b, a) if i in back else (a, b) for i, (a, b) in enumerate(edges)]
    layer = {v: 0 for v in ids}
    for _ in ids:
        for a, b in down:
            layer[b] = max(layer[b], layer[a] + 1)
    for v in ids:  # sources sit right before what they feed
        following = [layer[b] for a, b in down if a == v]
        if following and not any(b == v for _, b in down):
            layer[v] = min(following) - 1
    low = min(layer.values())
    layer = {v: k - low for v, k in layer.items()}
    count = max(layer.values()) + 1

    # Long lines pass through invisible slots, so they never cross a node.
    rows, chains = [[] for _ in range(count)], []
    for v in ids:
        rows[layer[v]].append(v)
    for i, (a, b) in enumerate(down):
        chain = [a]
        for k in range(layer[a] + 1, layer[b]):
            slot = ("slot", i, k)
            rows[k].append(slot)
            chain.append(slot)
        chains.append(chain + [b])
    up, dn = defaultdict(list), defaultdict(list)
    for chain in chains:
        for a, b in zip(chain, chain[1:]):
            dn[a].append(b)
            up[b].append(a)

    def crossings():
        total = 0
        for k in range(count - 1):
            place = {v: i for i, v in enumerate(rows[k + 1])}
            ends = [(i, place[b]) for i, a in enumerate(rows[k]) for b in dn[a]]
            total += sum(1 for x in ends for y in ends if x[0] < y[0] and x[1] > y[1])
        return total
    best, score = [list(r) for r in rows], crossings()
    for turn in range(12):
        order = range(1, count) if turn % 2 == 0 else range(count - 2, -1, -1)
        for k in order:
            near, side = (rows[k - 1], up) if turn % 2 == 0 else (rows[k + 1], dn)
            place = {v: i for i, v in enumerate(near)}
            old = {v: i for i, v in enumerate(rows[k])}
            rows[k].sort(key=lambda v: (sum(place[u] for u in side[v]) / len(side[v]) if side[v] else old[v], old[v]))
        if crossings() < score:
            best, score = [list(r) for r in rows], crossings()
    rows = best

    main, cross = size
    x0, y0, w, h = area
    span_m, span_c = (h, w) if tall else (w, h)
    gap_c = 14 if tall else 22

    def breadth(v):
        return 26 if isinstance(v, tuple) else cross
    for row in rows:
        need = sum(map(breadth, row)) + gap_c * (len(row) - 1)
        if need > span_c + .5:
            raise SceneError(f"{len(row)} nodes side by side do not fit. Split the scene, or {'use the wide format' if tall else 'set a larger height'}.")
    pos = {}
    for row in rows:
        c = (span_c - sum(map(breadth, row)) - gap_c * (len(row) - 1)) / 2
        for v in row:
            pos[v] = c + breadth(v) / 2
            c += breadth(v) + gap_c
    for turn in range(16):  # pull each node toward its neighbors, keeping order and distance
        for row in rows:
            want = []
            for v in row:
                near = up[v] + dn[v]
                real = [u for u in near if not isinstance(u, tuple)]
                near = real if real and not isinstance(v, tuple) else near
                want.append(sum(pos[u] for u in near) / len(near) if near else pos[v])
            lo, hi, edge = [], [0] * len(row), -gap_c
            for v, c in zip(row, want):
                c = max(c, edge + gap_c + breadth(v) / 2)
                lo.append(c)
                edge = c + breadth(v) / 2
            edge = span_c + gap_c
            for i in range(len(row) - 1, -1, -1):
                hi[i] = min(want[i], edge - gap_c - breadth(row[i]) / 2)
                edge = hi[i] - breadth(row[i]) / 2
            mid = [(a + b) / 2 for a, b in zip(lo, hi)]
            edge = -gap_c
            for i, v in enumerate(row):  # inside the area, in both directions
                mid[i] = max(mid[i], edge + gap_c + breadth(v) / 2)
                edge = mid[i] + breadth(v) / 2
            over = edge - span_c
            if over > 0:
                edge = span_c + gap_c
                for i in range(len(row) - 1, -1, -1):
                    mid[i] = min(mid[i], edge - gap_c - breadth(row[i]) / 2)
                    edge = mid[i] - breadth(row[i]) / 2
            pos.update(zip(row, mid))

    # Gaps between layers grow with the label they carry.
    needs = [34.0] * max(0, count - 1)
    for i, label in enumerate(labels):
        if label:
            k = layer[down[i][0]]
            needs[k] = max(needs[k], 46 if tall else text_width(label, 11, 600) + 44)
    free = span_m - main * count - sum(needs)
    if free < -.5:
        raise SceneError(f"{count} columns do not fit in {span_m:.0f}px. Use fewer steps, shorter line labels or the tall format.")
    if needs:
        extra = min(free / len(needs), 90 if not tall else 24)
        needs = [g + extra for g in needs]
        free -= extra * len(needs)
    start, at = free / 2, []
    for k in range(count):
        at.append(start)
        start += main + (needs[k] if k < len(needs) else 0)

    # Ports: each side of a node shares its length among its lines, in the order of their other ends.
    port = {}
    for row in rows:
        for v in row:
            for side, tag in ((up, 0), (dn, 1)):
                ends = [(pos[u], i, u) for i, chain in enumerate(chains) for a, b in zip(chain, chain[1:])
                        for u, w2 in ((a, b) if tag == 0 else (b, a),) if w2 == v]
                ends.sort(key=lambda e: e[:2])
                room = 0 if isinstance(v, tuple) else min(cross * .56, 20 * (len(ends) - 1))
                # A neighbor right in front gets the middle of the side, so its line is straight.
                front = [j for j, e in enumerate(ends) if abs(e[0] - pos[v]) < 1 and not isinstance(e[2], tuple)]
                step = room / max(1, len(ends) - 1)
                for j, (_, i, _) in enumerate(ends):
                    shift = j - (front[0] if len(front) == 1 else (len(ends) - 1) / 2)
                    port[v, tag, i] = pos[v] + max(-cross * .38, min(cross * .38, shift * step))
    # A single line between two single ports goes straight.
    bends = defaultdict(list)
    for i, chain in enumerate(chains):
        for a, b in zip(chain, chain[1:]):
            k = next(k for k, r in enumerate(rows) if a in r)
            p, q = port[a, 1, i], port[b, 0, i]
            if 0 < abs(p - q) < 9 and not isinstance(a, tuple) and not isinstance(b, tuple):
                port[a, 1, i] = port[b, 0, i] = p = q = (p + q) / 2
            if abs(p - q) > .5:
                bends[k].append((p, q, i))
    track = {}
    for k, items in bends.items():
        ups = sorted((x for x in items if x[1] < x[0]), key=lambda x: x[0])
        downs = sorted((x for x in items if x[1] >= x[0]), key=lambda x: -x[0])
        lanes = []  # segments that do not share a stretch can share a lane
        for p, q, i in ups + downs:
            lo, hi = sorted((p, q))
            for lane in lanes:
                if all(hi < a - 8 or lo > b + 8 or (p == p2 or q == q2) for a, b, p2, q2, _ in lane):
                    lane.append((lo, hi, p, q, i))
                    break
            else:
                lanes.append([(lo, hi, p, q, i)])
        for j, lane in enumerate(lanes):
            for *_, i in lane:
                track[i, k] = (j + 1) / (len(lanes) + 1)

    def xy(m, c):
        return (x0 + c, y0 + m) if tall else (x0 + m, y0 + c)
    nodes = {}
    for k, row in enumerate(rows):
        for v in row:
            if not isinstance(v, tuple):
                x, y = xy(at[k], pos[v] - cross / 2)
                nodes[v] = (x, y, cross, main) if tall else (x, y, main, cross)
    paths, spots = [], []
    for i, chain in enumerate(chains):
        pts, spot = [], None
        for a, b in zip(chain, chain[1:]):
            k = next(k for k, r in enumerate(rows) if a in r)
            p, q = port[a, 1, i], port[b, 0, i]
            m0, m1 = at[k] + main, at[k + 1]
            turn = m0 + (m1 - m0) * track.get((i, k), .5)
            if labels[i] and spot is None:
                if abs(p - q) > .5:
                    side = (m0 + turn) / 2 if tall else (turn + m1) / 2
                    spot = xy(turn, (p + q) / 2) if tall or abs(p - q) > 44 else xy((m0 + m1) / 2, q)
                else:
                    spot = xy((m0 + m1) / 2, p)
            pts += [xy(m0, p), xy(turn, p), xy(turn, q), xy(m1, q)]
        pts = clean(pts)
        paths.append(pts[::-1] if i in back else pts)
        spots.append(spot)
    return nodes, paths, spots, [[v for v in r if not isinstance(v, tuple)] for r in rows]
