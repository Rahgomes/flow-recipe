# Drawing by hand

Only when no ready kind tells the story. `examples/custom/banner.py` is a complete case.

```python
from flow_recipe.engine import Scene
from flow_recipe.objects import draw
from flow_recipe.themes import palette

s = Scene(880, 340, 9.0, palette("#a78bfa", "dark"), uid="my-scene/dark")  # width, height, seconds
s.title, s.desc = "...", "..."            # required by the checks
with s.group(s.lit(2.0)):                 # dim until 2.0s, then on; complete in the still frame
    s.card(40, 60, 200, 90)
    s.add(draw("server", s.c, 80, 105, .8))
    s.box(120, 60, 110, 90, "API", 15, 700)   # wraps, shrinks to 11px, then raises
```

| Method | Does |
| --- | --- |
| `lit(t)` `shown(t0, t1)` `grow(t0, t1)` `keyframes([(t, css)])` | return a `style` for a group or element |
| `group(style, still=True)` | `still=False` for things that must be gone when nothing moves |
| `card` `rect` `pill` `box` `text` | surfaces and text; prefer `box`, which measures |
| `connector(points)` `trace(points, t0, t1)` `packet(points, t0, t1)` | same points in the three, so the packet stays on the line |
| `packet(..., carry="key")` | an object travels instead of a dot |
| `ping(x, y, w, h, [t])` `badge(x, y, "ok", t)` `captions(y, [(t0, t1, text)])` | arrival flash, lasting mark, captions |

Rules the engine cannot enforce for you:

- Colors only from `s.c`: `accent` for text and lines, `fill` (exact brand) with `on_fill` for solid shapes. A fixed color breaks the other theme.
- The position goes in a group's `transform` attribute and the motion in the `style` of an inner
  element. A CSS transform replaces the attribute.
- Animate only `transform` and `opacity`. No filters, no blur.
- End with at least 1.5 seconds of rest. Then run `check` and `review`, as for any scene.
