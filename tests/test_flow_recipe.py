"""python3 -m unittest discover tests"""
import json
import random
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from flow_recipe import build, check, graph, mermaid, objects, themes  # noqa: E402
from flow_recipe.engine import Scene, SceneError, clean, text_width, wrap  # noqa: E402
from flow_recipe.layouts import KINDS  # noqa: E402


def crosses(a, b, box, slack=1):
    x, y, w, h = box
    return (max(a[0], b[0]) > x + slack and min(a[0], b[0]) < x + w - slack
            and max(a[1], b[1]) > y + slack and min(a[1], b[1]) < y + h - slack)


class Temp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def make(self, spec, name="scene"):
        path = self.dir / f"{name}.json"
        path.write_text(json.dumps(spec), encoding="utf-8")
        return build.build(path, self.dir / "out")


class Examples(Temp):
    def test_every_example_builds_clean(self):
        kinds = set()
        for path in sorted((ROOT / "examples").glob("*.json")):
            spec, done = build.build(path, self.dir)
            kinds.add(spec["kind"])
            for target, *_ in done:
                self.assertEqual(check.check(target), [], target.name)
        self.assertEqual(kinds, set(KINDS), "each kind needs an example")

    def test_same_scene_same_bytes(self):
        path = ROOT / "examples" / "checkout-flow.json"
        one = [d[0].read_bytes() for d in build.build(path, self.dir / "a")[1]]
        two = [d[0].read_bytes() for d in build.build(path, self.dir / "b")[1]]
        self.assertEqual(one, two)

    def test_languages_share_the_clock(self):
        _, done = build.build(ROOT / "examples" / "checkout-flow.json", self.dir)
        self.assertEqual(len({d[2] for d in done}), 3)
        self.assertEqual(len({d[1].dur for d in done}), 1)

    def test_brand_and_progress_share_the_foot(self):
        base = {"kind": "flow", "title": "T", "formats": ["tall"], "modes": ["dark"], "brand": "a-long-brand-name.example.com",
                "nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}], "edges": [["a", "b"]]}
        for count in (2, 5, 8):
            _, done = self.make({**base, "steps": [{"path": ["a", "b"], "say": f"Step {i}"} for i in range(count)]})
            scene = done[0][1]
            bars = re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)" height="3.4"', done[0][0].read_text(encoding="utf-8"))
            self.assertEqual(len(bars), count * 2)
            self.assertLess(max(float(x) + float(w) for x, w in bars), scene.brand_left)

    def test_node_ids_are_not_languages(self):
        flow = {"kind": "flow", "title": "T", "nodes": [{"id": "ui", "label": "UI"}, {"id": "db", "label": "DB", "note": "old"}],
                "edges": [["ui", "db"]], "steps": [{"path": ["ui", "db"], "carry": "key", "set": {"db": "new"}, "mark": {"db": "ok"}}]}
        _, done = self.make(flow)
        self.assertEqual(len(done), 2)
        markup = done[0][0].read_text(encoding="utf-8")
        self.assertIn(">old<", markup)
        self.assertIn(">new<", markup)
        flow["steps"][0]["set"] = {"db": {"en": "new", "pt": "novo"}}
        self.assertEqual({d[2] for d in self.make(flow)[1]}, {"en", "pt"})

    def test_ids_never_clash_on_one_page(self):
        _, done = build.build(ROOT / "examples" / "checkout-flow.json", self.dir)
        self.assertEqual(len({d[1].uid for d in done}), len(done))


class Text(unittest.TestCase):
    def test_words_are_never_split(self):
        text = "Reference architecture for internationalization"
        for width in range(60, 400, 7):
            lines = wrap(text, width, 13)
            if lines:
                self.assertEqual(" ".join(lines), text)
                self.assertTrue(all(text_width(x, 13) <= width for x in lines))

    def test_a_word_that_does_not_fit_is_an_error(self):
        self.assertIsNone(wrap("internationalization", 40, 13))
        s = Scene(400, 200, 5, themes.palette("ocean", "dark"))
        s.where = "node 'i18n'"
        s.box(0, 0, 40, 20, "internationalization")
        s.box(0, 0, 40, 20, "responsibilities")
        with self.assertRaisesRegex(SceneError, "(?s)node 'i18n'.*tall.*internationalization.*responsibilities"):
            s.svg()

    def test_scripts_without_spaces_wrap(self):
        self.assertGreater(len(wrap("支付成功后订单会被保存", 60, 13)), 1)


class Themes(unittest.TestCase):
    def test_any_brand_color_is_readable(self):
        rnd = random.Random(7)
        colors = ["#000000", "#ffffff", "#ffff00", "#777777"] + [f"#{rnd.randrange(1 << 24):06x}" for _ in range(60)]
        for theme in list(themes.PRESETS) + colors:
            for mode in ("dark", "light"):
                p = themes.palette(theme, mode)
                for fg in ("ink", "sub", "accent", "accent2", "ok", "warn", "bad"):
                    for bg in ("bg", "bg2", "panel", "panel2"):
                        self.assertGreaterEqual(themes.contrast(p[fg], p[bg]), 4.5, (theme, mode, fg, bg))
                self.assertGreaterEqual(themes.contrast(p["on_fill"], p["fill"]), 4.5)

    def test_bad_color_says_so(self):
        with self.assertRaisesRegex(ValueError, "#rrggbb"):
            themes.palette("#12", "dark")


class Graph(unittest.TestCase):
    def test_lines_never_cross_a_node(self):
        rnd, drawn = random.Random(3), 0
        for _ in range(400):
            ids = [f"n{i}" for i in range(rnd.randint(3, 9))]
            pairs = {(ids[i], ids[i + 1]) for i in range(len(ids) - 1) if rnd.random() < .7}
            for _ in range(rnd.randint(1, 5)):
                a, b = rnd.sample(ids, 2)
                pairs.add((a, b))
            edges = sorted(pairs)
            tall = rnd.random() < .5
            size, area = ((70, 96), (18, 0, 364, 1500)) if tall else ((100, 90), (28, 0, 824, 620))
            try:
                nodes, paths, _, _ = graph.layout(ids, edges, [""] * len(edges), size, area, tall)
            except SceneError:
                continue
            drawn += 1
            boxes = list(nodes.items())
            for i, (v, r) in enumerate(boxes):
                for u, q in boxes[i + 1:]:
                    self.assertFalse(r[0] < q[0] + q[2] and q[0] < r[0] + r[2] and r[1] < q[1] + q[3] and q[1] < r[1] + r[3], (u, v, edges))
            for e, path in zip(edges, paths):
                for a, b in zip(path, path[1:]):
                    self.assertTrue(abs(a[0] - b[0]) < .6 or abs(a[1] - b[1]) < .6, "lines are horizontal or vertical")
                    for v, box in nodes.items():
                        self.assertFalse(crosses(a, b, box), (e, v, edges))
        self.assertGreater(drawn, 200)

    def test_clean_keeps_corners(self):
        self.assertEqual(clean([(0, 0), (5, 0), (5, 0), (10, 0), (10, 8)]), [(0, 0), (10, 0), (10, 8)])


class Labels(Temp):
    def test_label_never_sits_on_another_line(self):
        spec = {"kind": "flow", "title": "Reset", "formats": ["wide", "tall"], "nodes": [{"id": i} for i in ("person", "api", "queue", "worker")],
                "edges": [["person", "api"], ["api", "queue"], ["queue", "worker"], ["worker", "person", "email"]]}
        from flow_recipe.layouts import free_spots
        lines = [[(50, 0), (50, 100)], [(50, 100), (90, 100), (90, 0), (50, 0)]]
        spot = free_spots(["", "email"], ["", "email"], lines, {}, [None, (50, 50)])[1]
        self.assertGreater(spot[0], 70)
        self.make(spec)


class Mermaid(unittest.TestCase):
    def test_shapes_labels_and_groups(self):
        nodes, edges = mermaid.parse("flowchart TD\n a[Start here] --> b{Valid?} & c[(Data)]\n b -->|yes| d\n b -. no .-> a\n %% note\n classDef x fill:#fff")
        by = {v["id"]: v for v in nodes}
        self.assertEqual(by["a"]["label"], "Start here")
        self.assertEqual(by["c"]["object"], "database")
        self.assertIn({"from": "b", "to": "d", "label": "yes"}, edges)
        self.assertIn({"from": "b", "to": "a", "label": "no", "dashed": True}, edges)
        self.assertEqual(len(edges), 4)

    def test_other_diagrams_are_refused(self):
        with self.assertRaisesRegex(SceneError, "flowchart"):
            mermaid.parse("sequenceDiagram\nA->>B: hi")


class Errors(Temp):
    flow = {"kind": "flow", "title": "T", "nodes": [{"id": "a"}, {"id": "b"}], "edges": [["a", "b"]]}

    def fails(self, text, **change):
        with self.assertRaisesRegex(ValueError, text):
            self.make({**self.flow, **change})

    def test_messages_name_the_problem(self):
        self.fails("unknown keys", colour="red")
        self.fails("unknown node", edges=[["a", "z"]])
        self.fails("no line between", steps=[{"path": ["b", "a", "b", "b"]}])
        self.fails("Missing 'pt'", title={"en": "T", "pt": "T"}, subtitle={"en": "only"})
        self.fails("Unknown object", nodes=[{"id": "a", "object": "dragon"}, {"id": "b"}])
        self.fails("not part of the title", highlight="zzz")
        self.fails("Unknown theme", theme="plaid")

    def test_nothing_is_written_when_something_fails(self):
        with self.assertRaisesRegex(ValueError, "tall"):
            self.make({**self.flow, "formats": ["wide", "tall"], "nodes": [{"id": "a", "note": "x" * 34}, {"id": "b"}]})
        self.assertFalse((self.dir / "out").exists())

    def test_text_is_escaped(self):
        _, done = self.make({**self.flow, "title": "a < b & <script>x</script>"})
        raw = done[0][0].read_text()
        self.assertNotIn("<script", raw)
        self.assertEqual(check.check(done[0][0]), [])


class Check(Temp):
    def test_finds_what_breaks_in_a_readme(self):
        def found(body, root='viewBox="0 0 9 9"'):
            path = self.dir / "x.svg"
            path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" {root}><title>t</title><desc>d</desc>{body}</svg>')
            return " ".join(m for _, m in check.check(path))
        self.assertEqual(found("<g/>"), "")
        self.assertIn("script", found("<script>1</script>"))
        self.assertIn("outside", found('<image href="https://example.com/a.png"/>'))
        self.assertIn("more than once", found('<g id="a"/><g id="a"/>'))
        self.assertIn("reduced-motion", found("<style>@keyframes a{to{opacity:0}}</style>"))
        self.assertIn("viewBox", found("<g/>", ""))


class Objects(unittest.TestCase):
    def test_all_objects_follow_the_theme(self):
        colors = themes.palette("ember", "light")
        for name in list(objects.OBJECTS) + list(objects.ALIASES):
            self.assertNotRegex(objects.draw(name, colors, 0, 0), r'(fill|stroke)="(A|B|P|S|L|I|G|ok|warn|bad)"')


if __name__ == "__main__":
    unittest.main()
